import asyncio
import logging
import requests
import base64
from typing import List, Dict, Optional
from .base import BaseProvider, PartItem, SearchResults, normalize_article


logger = logging.getLogger(__name__)


class ETSPProvider(BaseProvider):
    """
   КЛАСС ДЛЯ ОМЕГИ АВТОРИЗАЦИЯ И ПОИСК
    """
    
    PROVIDER_NAME = "etsp"
    PROVIDER_TITLE = "ETSP"
    
    def __init__(self, login: str = "csm", password: str = "", **kwargs):
        super().__init__(**kwargs)
        self.login = login
        self.password = password
        self.base_url = "https://ws.etsp.ru/v2/json"
        self.hash_session: Optional[str] = None
        self._session: Optional[requests.Session] = None
    
    async def connect(self) -> bool:
        """Авторизация """
        return await asyncio.to_thread(self._sync_connect)
    
    async def disconnect(self):
        """очистка сессии"""
        self.hash_session = None
        if self._session:
            self._session.close()
            self._session = None
    
    def _ensure_connected(self) -> bool:
        """проверка подключения"""
        if not self.hash_session:
            return self._sync_connect()
        return True
    
    def _sync_connect(self) -> bool:
        """Синхронная авторизация (для использования в синхронном коде)"""
        if not self.password:
            return False
        
        url = f"{self.base_url}/Security.svc/Logon"
        payload = {"Login": self.login, "Password": self.password}
        
        try:
            response = requests.post(url, json=payload, timeout=30)
            if response.status_code == 200:
                data = response.json()
                if data.get("Success"):
                    self.hash_session = data.get("Data")
                    if not self._session:
                        self._session = requests.Session()
                        self._session.headers.update({
                            "User-Agent": "SearchBot/1.0",
                            "Content-Type": "application/json",
                            "Accept": "application/json"
                        })
                    return True
            return False
        except Exception:
            return False
    
    async def search_parts(self, article: str) -> SearchResults:
        """
        Поиск по артикулу
        """
        return await asyncio.to_thread(self._search_parts_sync, article)

    def _search_parts_sync(self, article: str) -> SearchResults:
        """Синхронная часть поиска, запускается из async-кода через to_thread."""
        if not self._ensure_connected():
            return SearchResults(
                success=False,
                parts=[],
                error_message="Ошибка авторизации",
                provider_name=self.PROVIDER_TITLE
            )
        
        url = f"{self.base_url}/Search.svc/SearchBasic"
        payload = {
            "HashSession": self.hash_session,
            "Text": article,
            "WithAnalogsSearch": True
        }
        
        try:
            response = self._session.post(url, json=payload, timeout=30)
            
            if response.status_code != 200:
                return SearchResults(
                    success=False,
                    parts=[],
                    error_message=f"HTTP {response.status_code}",
                    provider_name=self.PROVIDER_TITLE
                )
            
            data = response.json()
            
            if not data.get("Success"):
                return SearchResults(
                    success=False,
                    parts=[],
                    error_message=data.get("Errors", ["Неизвестная ошибка"]),
                    provider_name=self.PROVIDER_TITLE
                )
            
            items = data.get("Data", {}).get("Items", [])
            logger.info(
                "ETSP raw results: query=%r normalized=%s count=%d",
                article,
                normalize_article(article),
                len(items)
            )
            parts = self._parse_items_with_details(items)
            
            return SearchResults(
                success=True,
                parts=parts,
                total=len(parts),
                provider_name=self.PROVIDER_TITLE
            )
            
        except Exception as e:
            return SearchResults(
                success=False,
                parts=[],
                error_message=str(e),
                provider_name=self.PROVIDER_TITLE
            )
    
    def _parse_items_with_details(self, items: List[Dict]) -> List[PartItem]:
        """Парсинг списка запчастей с получением цен и остатков"""
        parts = []
        
        for item in items:
            code = item.get('Code', '')
            clean_code = code.split('|')[0] if '|' in code else code
            
            article = self._decode_article(code)
            name = item.get('Name', '')
            manufacturer = item.get('ManufacturerName') or ''
            
            remains = self._get_remains_sync(clean_code)
            
            price = 0
            quantity = 0
            if remains:
                first = remains[0]
                price = first.get('Price', 0)
                qty = first.get('Quantity', 0)
                if isinstance(qty, str):
                    if '>' in qty:
                        quantity = 100
                    else:
                        try:
                            quantity = int(qty)
                        except:
                            quantity = 0
                else:
                    quantity = qty
            
            part = PartItem(
                code=clean_code,
                article=article,
                name=name,
                manufacturer=manufacturer,
                price=price,
                quantity=quantity,
                delivery_days=0,
                is_analog=item.get('IsAnalog', False),
                original_code=None,
                extra_data={
                    'provider_code': clean_code,
                    'encoded_code': code,
                    'decoded_article': article,
                    'normalized_article': normalize_article(article),
                    'unique_number': item.get('UniqueNumber'),
                    'group': item.get('Group'),
                    'subgroup': item.get('Subgroup'),
                    'code_image': item.get('CodeImagePart'),
                    'skuba_number': item.get('SkubaNumber'),
                    'omega_number': item.get('OmegaNumber'),
                    'note': item.get('Note'),
                    'remains': remains
                }
            )
            parts.append(part)
        
        return parts
    
    def _parse_items(self, items: List[Dict]) -> List[PartItem]:
        """Парсинг списка запчастей из ответа тут json"""
        parts = []
        
        for item in items:
            code = item.get('Code', '')
            clean_code = code.split('|')[0] if '|' in code else code
            
            # Декодируем артикул если есть |
            article = self._decode_article(code)
            
            part = PartItem(
                code=clean_code,
                article=article,
                name=item.get('Name', ''),
                manufacturer=item.get('ManufacturerName') or '',
                price=0,  # Цену получаем отдельно
                quantity=0,
                delivery_days=0,
                is_analog=item.get('IsAnalog', False),
                original_code=None,
                extra_data={
                    'provider_code': clean_code,
                    'encoded_code': code,
                    'decoded_article': article,
                    'normalized_article': normalize_article(article),
                    'unique_number': item.get('UniqueNumber'),
                    'group': item.get('Group'),
                    'subgroup': item.get('Subgroup'),
                    'code_image': item.get('CodeImagePart'),
                    'skuba_number': item.get('SkubaNumber'),
                    'omega_number': item.get('OmegaNumber'),
                    'note': item.get('Note')
                }
            )
            parts.append(part)
        
        return parts
    
    def _decode_article(self, encoded_code: str) -> str:
        """Декодирование артикула из base64"""
        try:
            if '|' in encoded_code:
                parts = encoded_code.split('|')
                if len(parts) == 2:
                    decoded = base64.b64decode(parts[1]).decode('utf-8')
                    return decoded
        except Exception:
            pass
        return encoded_code.split('|')[0] if '|' in encoded_code else encoded_code
    
    async def get_part_details(self, code: str) -> Optional[PartItem]:
        """Получение детальной информации о запчасти"""
        results = await self.search_parts(code)
        if results.success and results.parts:
            return results.parts[0]
        return None
    
    async def get_analogs(self, code: str) -> List[PartItem]:
        """Получение списка аналогов"""
        results = await self.search_parts(code)
        if results.success:
            return [p for p in results.parts if p.is_analog]
        return []
    
    def _get_remains_sync(self, code: str) -> List[Dict]:
        """Синхронное получение остатков"""
        if not self.hash_session:
            if not self._sync_connect():
                return []
        
        url = f"{self.base_url}/PartsRemains.svc/GetPartsRemainsByCode"
        payload = {
            "HashSession": self.hash_session,
            "Code": code
        }
        
        try:
            response = self._session.post(url, json=payload, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("Success"):
                    return data.get("Data", {}).get("Remains", [])
            return []
        except Exception:
            return []
    
    async def get_remains(self, code: str) -> List[Dict]:
        """
        Получение информации об остатках по коду
        """
        return await asyncio.to_thread(self._get_remains_sync, code)
    
    async def get_part_with_remains(self, code: str) -> Optional[PartItem]:
        """
        информация о запчасти и наличию 

        """
        parts_result = await self.search_parts(code)
        
        if not parts_result.success or not parts_result.parts:
            return None
        
        part = parts_result.parts[0]
        
        remains = await self.get_remains(part.code) # список
        
        if remains:
            first_remain = remains[0]
            part.price = first_remain.get('Price', 0)
            part.quantity = first_remain.get('Quantity', 0)
            part.delivery_days = first_remain.get('DeliveryDays', 0)
            part.extra_data['remains'] = remains
        
        return part
    
    def format_part_message(self, part: PartItem) -> str:
        """Форматирование"""
        msg = f"🔧 <b>{part.name}</b>\n\n"
        msg += f"📦 Артикул: <code>{part.article}</code>\n"
        
        if part.manufacturer:
            msg += f"🏭 Производитель: {part.manufacturer}\n"
        
        if part.price > 0:
            msg += f"💰 Цена: {self.format_price(part.price)}\n"
        
        if part.quantity > 0:
            msg += f"📊 В наличии: {part.quantity} шт.\n"
        
        msg += f"🚚 Доставка: {self.format_delivery(part.delivery_days)}\n"
        
        if part.is_analog:
            msg += "\n🔄 Это аналог\n"
        
        return msg
