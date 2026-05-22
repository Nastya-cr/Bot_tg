import asyncio
import logging
import requests
from typing import List, Dict, Optional
from .base import BaseProvider, PartItem, SearchResults, normalize_article


logger = logging.getLogger(__name__)


class TMTRProvider(BaseProvider):
    """
    КЛАСС ДЛЯ TRUCKMOTORS АВТОРИЗАЦИЯ И ПОИСК
    """

    PROVIDER_NAME = "tmtr"
    PROVIDER_TITLE = "TruckMotors"

    def __init__(self, login: str = "", password: str = "", **kwargs):
        super().__init__(**kwargs)
        self.login = login
        self.password = password
        self.base_url = "https://api.tmtr.ru/API.asmx"
        self._session: Optional[requests.Session] = None

    def _get_session(self) -> requests.Session:
        """получение сессии"""
        if not self._session:
            self._session = requests.Session()
            self._session.headers.update({
                "User-Agent": "SearchBot/1.0",
                "Content-Type": "application/json",
                "Accept": "application/json"
            })
        return self._session

    async def connect(self) -> bool:
        """проверка подключения"""
        return self._get_session() is not None

    async def disconnect(self):
        """очистка сессии"""
        if self._session:
            self._session.close()
            self._session = None

    async def search_parts(self, article: str) -> SearchResults:
        """
        Поиск по артикулу - метод PreProboy + Proboy для получения цен
        """
        return await asyncio.to_thread(self._search_parts_sync, article)

    def _search_parts_sync(self, article: str) -> SearchResults:
        """Синхронная часть поиска, запускается из async-кода через to_thread."""
        session = self._get_session()
        url = f"{self.base_url}/PreProboy"
        payload = {"article": article}
        query_norm = normalize_article(article)

        try:
            response = session.post(
                url,
                json=payload,
                headers={
                    "login": self.login,
                    "password": self.password
                },
                timeout=30
            )
            
            logger.info(f"PreProboy status: {response.status_code}")
            logger.info(f"PreProboy body: {response.text[:500]}")

            if response.status_code != 200:
                return SearchResults(
                    success=False,
                    parts=[],
                    error_message=f"HTTP {response.status_code}",
                    provider_name=self.PROVIDER_TITLE
                )

            data = response.json()
            items = data if isinstance(data, list) else []
            logger.info(
                "TMTR PreProboy raw results: query=%r normalized=%s count=%d",
                article,
                query_norm,
                len(items)
            )

            if not items:
                return SearchResults(
                    success=True,
                    parts=[],
                    total=0,
                    provider_name=self.PROVIDER_TITLE
                )

            seen_keys = set()
            priority_parts = []
            analog_parts = []
            other_parts = []
            
            for item in items:
                brand = item.get('brand', '')
                article_code = item.get('article', '')
                source_norm = normalize_article(article_code)
                source_exact = bool(source_norm and source_norm == query_norm)

                details = self._get_part_details_sync(article_code, brand)
                logger.info(
                    f"Proboy result for {article_code}/{brand}: "
                    f"details_count={len(details) if details else 0}"
                )

                if details:
                    detail_matched_query = False

                    for detail in details:
                        detail_norm = normalize_article(detail.article)

                        is_exact_detail = bool(detail_norm and detail_norm == query_norm)
                        is_confirmed_analog = bool(
                            not source_exact
                            and source_norm
                            and detail_norm
                            and detail_norm == source_norm
                        )

                        if not is_exact_detail and not is_confirmed_analog:
                            other_parts.append(detail)
                            logger.info(
                                "TMTR filtered untrusted detail: query=%s, source=%s, detail=%s, brand=%s",
                                query_norm,
                                source_norm,
                                detail_norm,
                                detail.manufacturer
                            )
                            continue

                        key = (
                            detail_norm,
                            detail.manufacturer,
                            detail.name,
                            detail.extra_data.get('stock_identifier'),
                            detail.extra_data.get('stock_name'),
                            detail.price
                        )

                        if key in seen_keys:
                            continue

                        seen_keys.add(key)

                        detail.extra_data.update({
                            'source_article': article_code,
                            'source_brand': brand,
                            'source_article_normalized': source_norm,
                            'source_exact_match': source_exact,
                            'query_normalized': query_norm
                        })

                        if is_exact_detail:
                            detail.is_analog = False
                            detail_matched_query = True
                            priority_parts.append(detail)
                        elif is_confirmed_analog:
                            detail.is_analog = True
                            analog_parts.append(detail)

                    if source_exact and not detail_matched_query:
                        priority_parts.append(PartItem(
                            code=article_code,
                            article=article_code,
                            name=item.get('name') or '',
                            manufacturer=brand,
                            price=0,
                            quantity=0,
                            delivery_days=0,
                            is_analog=False,
                            original_code=None,
                            extra_data={
                                'source_article': article_code,
                                'source_brand': brand,
                                'source_article_normalized': source_norm,
                                'source_exact_match': source_exact,
                                'query_normalized': query_norm,
                                'raiting': item.get('raiting', 0),
                                'note': 'Точная позиция из PreProboy; цены и остатки не вернул Proboy'
                            }
                        ))

                else:
                    part = PartItem(
                        code=article_code,
                        article=article_code,
                        name=item.get('name') or '',
                        manufacturer=brand,
                        price=0,
                        quantity=0,
                        delivery_days=0,
                        is_analog=False,
                        original_code=None,
                        extra_data={
                            'source_article': article_code,
                            'source_brand': brand,
                            'source_article_normalized': source_norm,
                            'source_exact_match': source_exact,
                            'query_normalized': query_norm,
                            'raiting': item.get('raiting', 0)
                        }
                    )

                    if source_exact:
                        priority_parts.append(part)
                    else:
                        other_parts.append(part)

                if len(priority_parts) + len(analog_parts) >= 30:
                    break

            parts = priority_parts[:30]

            if priority_parts:
                parts += analog_parts[:max(0, 30 - len(parts))]

            logger.info(
                "TMTR returning %d parts (exact=%d, analog=%d, other=%d)",
                len(parts),
                len(priority_parts),
                len(analog_parts),
                len(other_parts)
            )
            if source_exact and not detail_matched_query:
                priority_parts.append(PartItem(
                    code=article_code,
                    article=article_code,
                    name=item.get('name') or '',
                    manufacturer=brand,
                    price=0,
                    quantity=0,
                    delivery_days=0,
                    is_analog=False,
                    original_code=None,
                    extra_data={
                        'source_article': article_code,
                        'source_brand': brand,
                        'source_article_normalized': source_norm,
                        'source_exact_match': source_exact,
                        'query_normalized': query_norm,
                        'raiting': item.get('raiting', 0),
                        'note': 'Точная позиция из PreProboy; цены и остатки не вернул Proboy'
                    }
                ))
            else:
                    part = PartItem(
                    code=article_code,
                    article=article_code,
                    name=item.get('name') or '',
                    manufacturer=brand,
                    price=0,
                    quantity=0,
                    delivery_days=0,
                    is_analog=False,
                    original_code=None,
                    extra_data={
                        'source_article': article_code,
                        'source_brand': brand,
                        'source_article_normalized': source_norm,
                        'source_exact_match': source_exact,
                        'query_normalized': query_norm,
                        'raiting': item.get('raiting', 0)
                    }
            )
 

            return SearchResults(
                success=True,
                parts=parts,
                total=len(parts),
                provider_name=self.PROVIDER_TITLE
            )

        except Exception as e:
            logger.error(f"TMTR search exception: {e}")
            return SearchResults(
                success=False,
                parts=[],
                error_message=str(e),
                provider_name=self.PROVIDER_TITLE
            )

    def _parse_items(self, items: List[Dict]) -> List[PartItem]:
        """парсинг списка запчастей из ответа"""
        parts = []

        for item in items:
            part = PartItem(
                code=item.get('article', ''),
                article=item.get('article', ''),
                name=item.get('name') or '',
                manufacturer=item.get('brand', ''),
                price=0,
                quantity=0,
                delivery_days=0,
                is_analog=False,
                original_code=None,
                extra_data={
                    'raiting': item.get('raiting', 0)
                }
            )
            parts.append(part)

        return parts

    def _get_part_details_sync(self, code: str, brand: str = "") -> List[PartItem]:
        """
        Синхронное получение детальной информации о запчастях - метод Proboy
        """
        session = self._get_session()
        url = f"{self.base_url}/Proboy"
        payload = {
            "article": code,
            "brand": brand
        }

        try:
            response = session.post(
                url,
                json=payload,
                headers={
                    "login": self.login,
                    "password": self.password
                },
                timeout=30
            )

            logger = logging.getLogger(__name__)
            logger.info(f"Proboy response for {code}/{brand}: status={response.status_code}")
            logger.info(f"Proboy body: {response.text[:500]}")

            if response.status_code != 200:
                return []

            data = response.json()
            items = data if isinstance(data, list) else []

            if not items:
                logger.info(f"Proboy: no items for {code}/{brand}")
                return []

            return [self._parse_detail_item(item) for item in items]

        except Exception:
            return []

    async def get_part_details(self, code: str, brand: str = "") -> Optional[PartItem]:
        """Асинхронная обёртка - возвращает первый элемент"""
        details = await asyncio.to_thread(self._get_part_details_sync, code, brand)
        return details[0] if details else None

    def _parse_detail_item(self, item: Dict) -> PartItem:
        """парсинг детальной информации"""
        q = item.get('ShowedQuantity', 0)
        if isinstance(q, str):
            if '>' in q:
                quantity = 100
            else:
                try:
                    quantity = int(q)
                except:
                    quantity = 0
        else:
            quantity = int(q or 0)
        
        return PartItem(
            code=str(item.get('CrossID', '')),
            article=item.get('Article', ''),
            name=item.get('Nomenclature', ''),
            manufacturer=item.get('Producer', ''),
            price=item.get('Price', 0),
            quantity=quantity,
            delivery_days=item.get('DeliveryPeriod', 0),
            is_analog=False,
            original_code=None,
            extra_data={
                'cross_id': item.get('CrossID'),
                'hash_code': item.get('HashCode'),
                'stock_name': item.get('StockName'),
                'stock_identifier': item.get('StockIdentifier'),
                'min_party_quantity': item.get('MinPartyQuantity'),
                'min_pack_quantity': item.get('MinPackQuantity'),
                'guaranted_date': item.get('GuarantedDate'),
                'delivery_date': item.get('DeliveryDate'),
                'dead_line': item.get('DeadLine'),
                'os': item.get('OS'),
                'storage_code': item.get('StorageCode')
            }
        )

    async def get_analogs(self, code: str) -> List[PartItem]:
        """получение списка аналогов"""
        results = await self.search_parts(code)
        if results.success:
            return [p for p in results.parts if p.is_analog]
        return []

    async def get_remains(self, code: str) -> List[Dict]:
        """получение информации об остатках"""
        details = await self.get_part_details(code)
        if details and details.extra_data.get('cross_id'):
            return [details.extra_data]
        return []

    async def get_part_with_remains(self, code: str) -> Optional[PartItem]:
        """информация о запчасти и наличию"""
        return await self.get_part_details(code)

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
