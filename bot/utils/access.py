from functools import wraps
from aiogram.types import Message, CallbackQuery
from bot.config import Config


def is_admin():
    """
    Декоратор для проверки прав администратора
    Используется в хендлерах
    """
    def decorator(func):
        @wraps(func)
        async def wrapped(message: Message, *args, **kwargs):
            if message.from_user.id not in Config.ADMIN_IDS:
                await message.answer("❌ У вас нет прав администратора")
                return None
            return await func(message, *args, **kwargs)
        return wrapped
    return decorator


def is_admin_callback():
    """
    Декоратор для проверки прав администратора в callback_query
    """
    def decorator(func):
        @wraps(func)
        async def wrapped(callback: CallbackQuery, *args, **kwargs):
            if callback.from_user.id not in Config.ADMIN_IDS:
                await callback.answer("❌ У вас нет прав администратора", show_alert=True)
                return None
            return await func(callback, *args, **kwargs)
        return wrapped
    return decorator


def is_approved_user():
    """
    Декоратор для проверки доступа пользователя
    Блокирует всех кроме одобренных пользователей и админов
    """
    def decorator(func):
        @wraps(func)
        async def wrapped(message: Message, db, *args, **kwargs):
            # Админы всегда имеют доступ
            if message.from_user.id in Config.ADMIN_IDS:
                return await func(message, db, *args, **kwargs)
            
            # Проверяем одобрен ли пользователь
            user = await db.get_user(message.from_user.id)
            if not user or not user.get('is_approved'):
                await message.answer(
                    "🔒 Доступ ограничен\n\n"
                    "Вы ещё не зарегистрированы в системе.\n"
                    "Ваша заявка будет отправлена администратору.\n\n"
                    "Ожидайте подтверждения..."
                )
                return None
            
            return await func(message, db, *args, **kwargs)
        return wrapped
    return decorator
