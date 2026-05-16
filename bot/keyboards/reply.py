from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


class MainKeyboard:
    """Основная reply-клавиатура"""
    
    @staticmethod
    def create() -> ReplyKeyboardMarkup:
        keyboard = [
            [
                KeyboardButton(text="🔍 Поиск запчасти"),
                KeyboardButton(text="📋 История поиска")
            ],
            [
                KeyboardButton(text="ℹ️ Помощь"),
                KeyboardButton(text="⚙️ Настройки")
            ]
        ]
        
        return ReplyKeyboardMarkup(
            keyboard=keyboard,
            resize_keyboard=True,
            one_time_keyboard=False
        )
    
    @staticmethod
    def create_search_only() -> ReplyKeyboardMarkup:
        keyboard = [
            [KeyboardButton(text="🔍 Поиск запчасти")],
            [KeyboardButton(text="ℹ️ Помощь")]
        ]
        
        return ReplyKeyboardMarkup(
            keyboard=keyboard,
            resize_keyboard=True
        )
    
    @staticmethod
    def create_cancel() -> ReplyKeyboardMarkup:
        keyboard = [
            [KeyboardButton(text="❌ Отмена")]
        ]
        
        return ReplyKeyboardMarkup(
            keyboard=keyboard,
            resize_keyboard=True
        )
