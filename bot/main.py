import asyncio
import logging
import sys
from pathlib import Path

# Добавляем корень проекта в sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.fsm.storage.memory import MemoryStorage
from bot.config import Config
from bot.database import Database
from bot.handlers import start_router, search_router, help_router
from bot.handlers.admin import router as admin_router
from bot.services.etsp_provider import ETSPProvider
from bot.services.tmtr_provider import TMTRProvider

from bot.config import config

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# Middleware для передачи БД в хендлеры
class DatabaseMiddleware:
    def __init__(self, db: Database):
        self.db = db
    
    async def __call__(self, handler, event, data):
        data["db"] = self.db
        return await handler(event, data)


async def main():
    """Запуск бота"""
    
    # Валидация конфигурации
    try:
        Config.validate()
    except ValueError as e:
        logger.error(f"Ошибка конфигурации: {e}")
        return
    
    # Инициализация бота и диспетчера
   
    proxy_url = Config.PROXY_URL.strip() if Config.PROXY_URL else None

    if proxy_url:
        logger.info(f"🌐 Используется прокси: {proxy_url}")
        session = AiohttpSession(proxy=proxy_url)
    else:
        logger.info("🌐 Прокси не используется")
        session = AiohttpSession()

    bot = Bot(
        token=config.BOT_TOKEN,
        session=session,
        default=DefaultBotProperties(parse_mode="HTML")
    )
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Инициализация базы данных
    db = Database()
    await db.connect()
    
    # Регистрация middleware
    dp.message.middleware(DatabaseMiddleware(db))
    dp.callback_query.middleware(DatabaseMiddleware(db))
    
    # Регистрация роутеров
    dp.include_router(start_router)
    dp.include_router(search_router)
    dp.include_router(help_router)
    dp.include_router(admin_router)
    
    # Инициализация поставщика ETSP
    etsp_provider = ETSPProvider(
        login=Config.ETSP_LOGIN,
        password=Config.ETSP_PASSWORD
    )
    await etsp_provider.connect()

    # Инициализация поставщика TMTR
    tmtr_provider = TMTRProvider(
        login=Config.TMTR_LOGIN,
        password=Config.TMTR_PASSWORD
    )
    await tmtr_provider.connect()

    logger.info("✅ ETSP Provider подключён")
    logger.info("✅ TMTR Provider подключён")
    try:
        me = await bot.get_me()
        logger.info(f"✅ Telegram доступен: @{me.username}")
    except Exception as e:
        logger.error(f"❌ Ошибка подключения к Telegram: {e}", exc_info=True)
        await db.disconnect()
        await etsp_provider.disconnect()
        await tmtr_provider.disconnect()
        await bot.session.close()
        return
    
    logger.info("🤖 Бот запускается...")
    
    try:
        # Запуск polling
        await dp.start_polling(bot)
    finally:
        # Корректное завершение работы
        await db.disconnect()
        await etsp_provider.disconnect()
        await tmtr_provider.disconnect()
        await bot.session.close()
        logger.info("👋 Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Получен сигнал остановки")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
