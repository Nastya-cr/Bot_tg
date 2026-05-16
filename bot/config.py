import os
from pathlib import Path
from dotenv import load_dotenv
from typing import Union

# Загружаем переменные окружения
load_dotenv()

# Пути
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)


class Config:
    """Конфигурация бота"""
    
    # Telegram
    BOT_TOKEN: str = os.getenv( "BOT_TOKEN" )
    PROXY_URL_RAW = os.getenv("PROXY_URL", "")
    PROXY_URL: Union[str, None] = PROXY_URL_RAW.strip() or None
    
    # ETSP API
    ETSP_LOGIN: str = os.getenv("ETSP_LOGIN", "")
    ETSP_PASSWORD: str = os.getenv("ETSP_PASSWORD", "")

    # TMTR API
    TMTR_LOGIN: str = os.getenv("TMTR_LOGIN", "")
    TMTR_PASSWORD: str = os.getenv("TMTR_PASSWORD", "")
    
    # Database
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", str(DATA_DIR / "bot.db"))
    
    # Admin IDs
    ADMIN_IDS: list = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]
    
    # Pagination
    PAGE_SIZE: int = 5  # Количество товаров на странице
    
    @classmethod
    def validate(cls) -> bool:
        """Проверка необходимых настроек"""
        if not cls.BOT_TOKEN:
            raise ValueError("BOT_TOKEN не настроен в .env файле")
        if not cls.ETSP_PASSWORD:
            raise ValueError("ETSP_PASSWORD не настроен в .env файле")
        if not cls.TMTR_PASSWORD:
            raise ValueError("TMTR_PASSWORD не настроен в .env файле")
        if not cls.ADMIN_IDS:
            raise ValueError("ADMIN_IDS не настроен в .env файле")
        return True
config = Config()