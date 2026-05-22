from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from bot.keyboards.reply import MainKeyboard
from bot.database import Database
from bot.utils import is_approved_user
from bot.config import Config

router = Router(name="start")


SETTINGS_PAGE_SIZES = [5, 10, 15, 20]
SETTINGS_LANGUAGES = {'ru': '🇷🇺 Русский', 'en': '🇬🇧 English'}
SETTINGS_LANG_CYCLE = {'ru': 'en', 'en': 'ru'}


def _settings_text(settings: dict) -> str:
    page_size = settings.get('page_size', Config.PAGE_SIZE)
    lang = settings.get('language', 'ru')
    text = "⚙️ <b>Settings</b>\n\n" if lang == 'en' else "⚙️ <b>Настройки</b>\n\n"
    if lang == 'en':
        text += f"📄 Results per page: <b>{page_size}</b>\n"
        text += f"🌐 Language: <b>{SETTINGS_LANGUAGES.get(lang, '🇷🇺 Русский')}</b>\n\n"
        text += "Tap an option to change it."
    else:
        text += f"📄 Результатов на странице: <b>{page_size}</b>\n"
        text += f"🌐 Язык: <b>{SETTINGS_LANGUAGES.get(lang, '🇷🇺 Русский')}</b>\n\n"
        text += "Нажмите на пункт, чтобы изменить."
    return text


def _settings_keyboard(settings: dict) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    page_size = settings.get('page_size', Config.PAGE_SIZE)
    lang = settings.get('language', 'ru')
    lang_label = SETTINGS_LANGUAGES.get(lang, '🇷🇺 Русский')
    builder.button(text=f"📄 Стр.: {page_size}", callback_data="settings_pagesize")
    builder.button(text=f"{lang_label}", callback_data="settings_language")
    builder.button(text="⬅️ Закрыть", callback_data="settings_back")
    builder.adjust(1)
    return builder.as_markup()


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





@router.message(F.text.in_({"❌ Отмена", "Прекратить поиск"}))
async def cmd_cancel(message: Message, state: FSMContext):
    """Отмена текущего действия"""
    data = await state.get_data()
    settings = data.get('settings')
    await state.clear()
    if settings:
        await state.update_data(settings=settings)
    await message.answer(
        "❌ Действие отменено.\nВыберите команду из меню:",
        reply_markup=MainKeyboard.create()
    )

@router.message(F.text == "⚙️ Настройки")
async def cmd_settings(message: Message, state: FSMContext):
    """Настройки бота"""
    settings = await _get_settings(state)
    text = _settings_text(settings)
    keyboard = _settings_keyboard(settings)
    await message.answer(text, reply_markup=keyboard)


@router.callback_query(F.data == "settings_back")
async def cb_settings_back(callback: CallbackQuery, state: FSMContext):
    """Закрыть настройки"""
    await callback.message.delete()
    await callback.answer()


@router.callback_query(F.data == "settings_pagesize")
async def cb_settings_pagesize(callback: CallbackQuery, state: FSMContext):
    """Изменить количество результатов на странице"""
    settings = await _get_settings(state)
    current = settings.get('page_size', Config.PAGE_SIZE)
    idx = SETTINGS_PAGE_SIZES.index(current) if current in SETTINGS_PAGE_SIZES else 0
    new_size = SETTINGS_PAGE_SIZES[(idx + 1) % len(SETTINGS_PAGE_SIZES)]
    settings['page_size'] = new_size
    await state.update_data(settings=settings)
    try:
        await callback.message.edit_text(
            _settings_text(settings),
            reply_markup=_settings_keyboard(settings)
        )
    except Exception:
        pass
    await callback.answer()


@router.callback_query(F.data == "settings_language")
async def cb_settings_language(callback: CallbackQuery, state: FSMContext):
    """Переключить язык"""
    settings = await _get_settings(state)
    current = settings.get('language', 'ru')
    settings['language'] = SETTINGS_LANG_CYCLE.get(current, 'ru')
    await state.update_data(settings=settings)
    try:
        await callback.message.edit_text(
            _settings_text(settings),
            reply_markup=_settings_keyboard(settings)
        )
    except Exception:
        pass
    await callback.answer()


async def _get_settings(state: FSMContext) -> dict:
    """Получить настройки из состояния"""
    data = await state.get_data()
    return data.get('settings', {})
