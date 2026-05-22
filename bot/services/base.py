from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any
from dataclasses import dataclass


def normalize_article(article: str) -> str:
    """Нормализует артикул для сравнения: только буквы/цифры в верхнем регистре."""
    if article is None:
        return ""
    return "".join(ch for ch in str(article).upper() if ch.isalnum())


@dataclass
class PartItem:
    """Модель запчасти"""
    code: str  # Внутренний код поставщика
    article: str  # Артикул производителя
    name: str  # Название
    manufacturer: str  # Производитель
    price: float  # Цена
    quantity: int  # Количество
    delivery_days: int  # Срок доставки в днях
    is_analog: bool = False  # Является ли аналогом
    original_code: str = None  # Код оригинала (для аналогов)
    extra_data: Dict = None  # Дополнительные данные
    
    def __post_init__(self):
        if self.extra_data is None:
            self.extra_data = {}


@dataclass
class SearchResults:
    """Результаты поиска"""
    success: bool
    parts: List[PartItem]
    total: int = 0
    error_message: str = None
    provider_name: str = "Unknown"


class BaseProvider(ABC):
    """
    Базовый класс для всех поставщиков запчастей.
    Все поставщики должны наследоваться от этого класса.
    """
    
    # Уникальное имя поставщика
    PROVIDER_NAME: str = "base"
    PROVIDER_TITLE: str = "Базовый поставщик"
    
    def __init__(self, **kwargs):
        """
        принимает параметры подключения
        """
        self.config = kwargs
        self._session = None
    
    @abstractmethod
    async def connect(self) -> bool:
        """
        Проверка подключения тру,фолс
        """
        pass
    
    @abstractmethod
    async def disconnect(self):
        pass
    
    @abstractmethod
    async def search_parts(self, article: str) -> SearchResults:
        pass
    
    @abstractmethod
    async def get_part_details(self, code: str) -> Optional[PartItem]:
        """
        Получение подробной информации о запчасти
        
        Args:
            code: Код запчасти
            
        Returns:
            PartItem или None если не найдено
        """
        pass
    
    @abstractmethod
    async def get_analogs(self, code: str) -> List[PartItem]:
        """
        Получение списка аналогов для запчасти
        
        Args:
            code: Код запчасти
            
        Returns:
            Список аналогов
        """
        pass
    
    @abstractmethod
    async def get_remains(self, code: str) -> List[Dict]:
        """
        Получение информации об остатках
        
        Args:
            code: Код запчасти
            
        Returns:
            Список остатков по складам
        """
        pass
    
    def format_price(self, price: float) -> str:
        """Форматирование цены для вывода"""
        return f"{price:,.2f} ₽".replace(",", " ")
    
    def format_delivery(self, days: int) -> str:
        """Форматирование срока доставки"""
        if days == 0:
            return "В наличии"
        elif days == 1:
            return "1 день"
        elif days <= 4:
            return f"{days} дня"
        else:
            return f"{days} дней"


class ProviderRegistry:
    """Реестр поставщиков"""
    
    _providers: Dict[str, BaseProvider] = {}
    
    @classmethod
    def register(cls, provider_class: type) -> type:
        """
        Декоратор для регистрации поставщика
        
        Usage:
            @ProviderRegistry.register
            class MyProvider(BaseProvider):
                ...
        """
        provider_instance = provider_class()
        cls._providers[provider_instance.PROVIDER_NAME] = provider_instance
        return provider_class
    
    @classmethod
    def get_provider(cls, name: str) -> Optional[BaseProvider]:
        """Получить поставщика по имени"""
        return cls._providers.get(name)
    
    @classmethod
    def get_all_providers(cls) -> Dict[str, BaseProvider]:
        """Получить всех зарегистрированных поставщиков"""
        return cls._providers.copy()
    
    @classmethod
    async def search_all(cls, article: str) -> List[SearchResults]:
        """
        Поиск запчасти во всех доступных поставщиках
        
        Args:
            article: Артикул для поиска
            
        Returns:
            Список результатов от всех поставщиков
        """
        results = []
        for provider in cls._providers.values():
            try:
                search_result = await provider.search_parts(article)
                results.append(search_result)
            except Exception as e:
                results.append(SearchResults(
                    success=False,
                    parts=[],
                    error_message=str(e),
                    provider_name=provider.PROVIDER_TITLE
                ))
        return results
