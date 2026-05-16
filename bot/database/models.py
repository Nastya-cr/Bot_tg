"""
Модели данных для базы данных
Используются для типизации и документации
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class User:
    """Пользователь бота"""
    id: int
    telegram_id: int
    username: Optional[str]
    first_name: Optional[str]
    last_name: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass
class SearchHistory:
    """История поиска пользователя"""
    id: int
    user_id: int
    query: str
    provider: str
    results_count: int
    created_at: datetime


@dataclass
class PartAnalogue:
    """Аналог запчасти"""
    id: int
    original_article: str
    analogue_article: str
    provider: str
    created_at: datetime
