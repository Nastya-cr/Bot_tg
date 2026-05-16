from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from ..keyboards.reply import MainKeyboard

router = Router(name="help")

@router.message(F.text == "ℹ️ Помощь")
async def help_button(message: Message):
    await cmd_help(message)
    
@router.message(Command("help"))
async def cmd_help(message: Message):
    """Обработчик команды /help"""
    help_text = "ℹ️ <b>Помощь</b>\n\n"
    help_text += "🔍 <b>Поиск запчастей</b>\n"
    help_text += "Просто введите артикул детали (например: 85-17013-sx)\n\n"
    help_text += "📋 <b>История поиска</b>\n"
    help_text += "Посмотреть последние запросы\n\n"
    help_text += "⚙️ <b>Настройки</b>\n"
    help_text += "Настройка параметров поиска\n\n"
    help_text += "📞 <b>Поддержка</b>\n"
    help_text += "По вопросам обращайтесь к администратору"
    
    await message.answer(help_text)
