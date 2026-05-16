from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from bot.keyboards.reply import MainKeyboard
from bot.database import Database
from bot.utils import is_approved_user
from bot.config import Config

router = Router(name="start")


@router.message(Command("start"))
async def cmd_start(message: Message, db: Database, state: FSMContext):
    """Обработчик команды /start"""
    # Проверяем админ ли это

        

    
    # Проверяем админ ли это
    if message.from_user.id in Config.ADMIN_IDS:
        user = await db.get_user(message.from_user.id)
        if not user:
            await db.add_user(
                telegram_id=message.from_user.id,
                username=message.from_user.username,
                first_name=message.from_user.first_name,
                last_name=message.from_user.last_name
            )
        await message.answer(
            f"👋 Привет, {message.from_user.first_name}!\n\n"
            "Вы администратор.\n"
            "Используйте /admin для панели управления.",
            reply_markup=MainKeyboard.create()
        )
        return
    
    # Проверяем есть ли уже доступ
    user = await db.get_user(message.from_user.id)
    if user and user.get('is_approved'):
        await message.answer(
            f"👋 Привет, {message.from_user.first_name}!\n\n"
            "У вас уже есть доступ к боту.\n"
            "Нажмите 🔍 Поиск запчасти, чтобы начать.",
            reply_markup=MainKeyboard.create()
        )
        return
    
    # Создаём заявку на доступ
    await db.create_access_request(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name
    )
    

     # Сразу добавляем в таблицу users (is_approved=0)
    existing = await db.get_user(message.from_user.id)
    if not existing:
        await db.add_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
            last_name=message.from_user.last_name
        )


    await message.answer(
        f"👋 Привет, {message.from_user.first_name}!\n\n"
        "🔒 <b>Доступ к боту ограничен</b>\n\n"
        "Ваша заявка отправлена администратору.\n"
        "После подтверждения вы сможете пользоваться ботом.\n\n"
        "⏳ Ожидайте уведомления..."
    )
    
    # Уведомляем админов
    for admin_id in Config.ADMIN_IDS:
        try:
            await message.bot.send_message(
                admin_id,
                f"🔔 <b>Новая заявка на доступ</b>\n\n"
                f"👤 {message.from_user.first_name} {message.from_user.last_name or ''}\n"
                f"🆔 <code>{message.from_user.id}</code>\n"
                f"📝 @{message.from_user.username or 'без username'}\n\n"
                f"Используйте /requests для просмотра"
            )
        except Exception:
            pass  # Админ мог заблокировать бота





@router.message(F.text == "❌ Отмена")
async def cmd_cancel(message: Message, state: FSMContext):
    """Отмена текущего действия"""
    await state.clear()
    await message.answer(
        "❌ Действие отменено.\nВыберите команду из меню:",
        reply_markup=MainKeyboard.create()
    )

@router.message(F.text == "⚙️ Настройки")
async def cmd_settings(message: Message):
    await message.answer("⚙️ Настройки пока не реализованы")
