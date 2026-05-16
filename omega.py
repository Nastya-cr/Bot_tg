import requests
import json
import os
from dotenv import load_dotenv
import base64

load_dotenv()

class ETSPRawClient:
    """
    Клиент 
    """
    
    def __init__(self, login: str, password: str):
        self.login = login
        self.password = password
        self.base_url = "https://ws.etsp.ru/v2/json"
        self.hash_session = None
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept": "application/json"
        })
    
    def logon(self):
        """Авторизация """
        url = f"{self.base_url}/Security.svc/Logon"
        payload = {"Login": self.login, "Password": self.password}
        
        response = self.session.post(url, json=payload, timeout=30)
        if response.status_code == 200:
            data = response.json()
            if data.get("Success"):
                self.hash_session = data.get("Data")
        return response.json() if response.status_code == 200 else None
    
    def search_raw(self, text: str, with_analogs: bool = True):
        """Поиск детали """
        if not self.hash_session:
            print("❌ Нет сессии")
            return None
            
        url = f"{self.base_url}/Search.svc/SearchBasic"
        payload = {
            "HashSession": self.hash_session,
            "Text": text,
            "WithAnalogsSearch": with_analogs
        }
        
        response = self.session.post(url, json=payload, timeout=30)
        print(f"\n🔍 SEARCH '{text}' RESPONSE ({response.status_code}):")
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
        return response.json() if response.status_code == 200 else None
    
    def search_with_analogs(self, text: str):
        """
        Поиск детали с аналогами. Возвращает список всех найденных деталей.
        """
        result = self.search_raw(text, with_analogs=True)
        if result and result.get("Success"):
            return result.get("Data", {}).get("Items", [])
        return []
    
    def get_remains(self, code: str):
        """
        Получение остатков по коду детали. Возвращает список остатков.
        """
        if not self.hash_session:
            return None
        
        # Очищаем код от части после |
        clean_code = code.split('|')[0] if '|' in code else code
        
        url = f"{self.base_url}/PartsRemains.svc/GetPartsRemainsByCode"
        payload = {
            "HashSession": self.hash_session,
            "Code": clean_code
        }
        
        response = self.session.post(url, json=payload, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            if data.get("Success"):
                return data.get("Data", {}).get("Remains", [])
        return []
    
    def get_remains_by_code(self, code: str):
        """Остатки по коду (сырой ответ)"""
        if not self.hash_session:
            print("❌ Нет сессии")
            return None
            
        url = f"{self.base_url}/PartsRemains.svc/GetPartsRemainsByCode"
        payload = {
            "HashSession": self.hash_session,
            "Code": code
        }
        
        response = self.session.post(url, json=payload, timeout=30)
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
        return response.json() if response.status_code == 200 else None
    
    def get_remains_by_manufacturer(self, manufacturer_number: str, manufacturer_name: str = ""):
        """Остатки по номеру производителя """
        if not self.hash_session:
            print("❌ Нет сессии")
            return None
            
        url = f"{self.base_url}/PartsRemains.svc/GetPartsRemainsByManufacturerNumber"
        payload = {
            "HashSession": self.hash_session,
            "ManufacturerNumber": manufacturer_number,
            "ManufacturerName": manufacturer_name
        }
        
        response = self.session.post(url, json=payload, timeout=30)
        print(f"\n🏭 GET_REMAINS_BY_MANUFACTURER '{manufacturer_number}' RESPONSE ({response.status_code}):")
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
        return response.json() if response.status_code == 200 else None
    
    def get_storages_info(self):
        """Информация о складах """
        if not self.hash_session:
            print("❌ Нет сессии")
            return None
            
        url = f"{self.base_url}/PartsRemains.svc/GetStoragesInfo"
        payload = {"HashSession": self.hash_session}
        
        response = self.session.post(url, json=payload, timeout=30)
        print(f"\n🏢 GET_STORAGES_INFO RESPONSE ({response.status_code}):")
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
        return response.json() if response.status_code == 200 else None
    
    def search_exact_match(self, text: str):
        """
        Поиск только точных совпадений
        """
        items = self.search_with_analogs(text)
        if not items:
            return None
        
        # Фильтруем по точному совпадению в Code или UniqueNumber
        exact = []
        text_lower = text.lower()
        for item in items:
            code = item.get('Code', '').lower()
            unique = item.get('UniqueNumber', '').lower() if item.get('UniqueNumber') else ''
            
            if text_lower in code or text_lower in unique:
                exact.append(item)
        
        return exact
    
    def decode_manufacturer_code(self, encoded_code: str):
        """
        Декодирует часть после | в обычный артикул
        Пример: "ADAzMDEwNzE5MzA=" -> "0301071930"
        """
        try:
            if '|' in encoded_code:
                parts = encoded_code.split('|')
                if len(parts) == 2:
                    decoded = base64.b64decode(parts[1]).decode('utf-8')
                    return {
                        'etsp_code': parts[0],
                        'encoded': parts[1],
                        'decoded': decoded,
                        'full': encoded_code
                    }
        except:
            pass
        return {'full': encoded_code}

def main():
    client = ETSPRawClient(
        os.getenv("ETSP_LOGIN", "csm"),
        os.getenv("ETSP_PASSWORD")
    )

    if not client.logon():
        print("❌ Не удалось авторизоваться")
        return

    print("=" * 70)
    print("ТЕСТИРОВАНИЕ ETSP API - СЫРОЙ ВЫВОД")
    print("=" * 70)

    # Тестовые артикулы
    search_term = "0301071930"
    
    print(f"\n🔍 ПОИСК: {search_term}")
    print("\n📦 СЫРОЙ ОТВЕТ SEARCH:")
    print("=" * 70)
    
    # 1. Поиск с аналогами - сырой ответ
    result = client.search_raw(search_term, with_analogs=True)
    
    if not result or not result.get("Success"):
        print("❌ Ошибка поиска")
        return
    
    # 2. Теперь получим остатки по каждому коду
    items = result.get("Data", {}).get("Items", [])
    print(f"\n✅ Найдено Items: {len(items)}")
    
    for idx, item in enumerate(items, 1):
        print(f"\n{'='*60}")
        print(f"ITEM {idx}:")
        print(f"  IsAnalog: {item.get('IsAnalog')}")
        print(f"  Code: {item.get('Code')}")
        print(f"  Name: {item.get('Name')}")
        print(f"  Group: {item.get('Group')}")
        print(f"  UniqueNumber: {item.get('UniqueNumber')}")
        print(f"  OmegaNumber: {item.get('OmegaNumber')}")
        
        # Декодированный артикул
        code_info = client.decode_manufacturer_code(item.get('Code', ''))
        print(f"  Decoded: {code_info.get('decoded', 'N/A')}")
        
        # Остатки
        print(f"\n  📊 ОСТАТКИ:")
        remains = client.get_remains(item["Code"])
        
        if remains:
            for r_idx, r in enumerate(remains[:3], 1):
                print(f"\n  Остаток {r_idx}:")
                print(f"    GoodsCode: {r.get('GoodsCode')}")
                print(f"    Manufacturer: {r.get('ManufacturerName')}")
                print(f"    Price: {r.get('Price')}")
                print(f"    Quantity: {r.get('Quantity')}")
                print(f"    Storage: {r.get('StorageName')}")
        else:
            print("  ❌ Нет остатков")
    
    # 3. Сырой ответ с остатками для первого кода
    if items:
        first_code = items[0].get('Code', '').split('|')[0]
        print(f"\n{'='*70}")
        print(f"📦 СЫРОЙ ОТВЕТ GET_REMAINS (Code: {first_code}):")
        print("=" * 70)
        client.get_remains_by_code(first_code)


def test_storages():
    """Тест: получение информации о складах"""
    client = ETSPRawClient(
        os.getenv("ETSP_LOGIN", "csm"),
        os.getenv("ETSP_PASSWORD")
    )
    
    if not client.logon():
        return
    
    print("\n" + "="*70)
    print("🏢 ТЕСТ: Получение информации о складах")
    print("="*70)
    
    client.get_storages_info()


def test_exact_search():
    """Тест: точный поиск"""
    client = ETSPRawClient(
        os.getenv("ETSP_LOGIN", "csm"),
        os.getenv("ETSP_PASSWORD")
    )
    
    if not client.logon():
        return
    
    search_term = "0301071930"
    print(f"\n🔍 Точный поиск: {search_term}")
    
    exact = client.search_exact_match(search_term)
    if exact:
        print(f"✅ Найдено {len(exact)} точных совпадений")
        for item in exact:
            print(f"   - {item.get('Name')} ({item.get('Code')})")
    else:
        print("❌ Точных совпадений не найдено")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "storages":
            test_storages()
        elif cmd == "exact":
            test_exact_search()
        else:
            print(f"Неизвестная команда: {cmd}")
            print("Доступные команды: storages, exact")
    else:
        main()