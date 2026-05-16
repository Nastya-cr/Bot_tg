from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from typing import List, Optional


class PartsKeyboard:
    """Клавиатура для списка запчастей"""
    
    @staticmethod
    def create_part_select(parts: List[dict], page: int = 0) -> InlineKeyboardMarkup:
        """
        Клавиатура для выбора запчасти из списка
        
        Args:
            parts: Список запчастей (каждая должна иметь 'id' или 'code')
            page: Номер текущей страницы
        """
        keyboard = []
        
        for part in parts:
            # Используем код или уникальный идентификатор
            part_id = part.get('code') or part.get('UniqueNumber') or str(parts.index(part))
            part_name = part.get('name', 'Запчасть')[:40]
            
            row = [InlineKeyboardButton(
                text=f"🔧 {part_name}",
                callback_data=f"part_select:{part_id}:{page}"
            )]
            keyboard.append(row)
        
        return InlineKeyboardMarkup(inline_keyboard=keyboard)
    
    @staticmethod
    def create_part_details(part_code: str, page: int = 0) -> InlineKeyboardMarkup:
        """
        Клавиатура для деталей запчасти
        
        Args:
            part_code: Код запчасти
            page: Номер страницы для возврата
        """
        keyboard = [
            [
                InlineKeyboardButton(
                    text="📋 Подробнее",
                    callback_data=f"part_details:{part_code}:{page}"
                ),
                InlineKeyboardButton(
                    text="🛒 Заказать",
                    callback_data=f"part_order:{part_code}:{page}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Назад к списку",
                    callback_data=f"parts_back:{page}"
                )
            ]
        ]
        
        return InlineKeyboardMarkup(inline_keyboard=keyboard)
    
    @staticmethod
    def create_analogs_list(analogs: List[dict], original_code: str) -> InlineKeyboardMarkup:
        """
        Клавиатура для списка аналогов
        
        Args:
            analogs: Список аналогов
            original_code: Код оригинальной запчасти
        """
        keyboard = []
        
        for analog in analogs[:10]:  # Ограничиваем количество
            analog_code = analog.get('code', '')
            analog_name = analog.get('name', 'Аналог')[:30]
            
            keyboard.append([InlineKeyboardButton(
                text=f"🔄 {analog_name}",
                callback_data=f"analog_select:{analog_code}"
            )])
        
        keyboard.append([InlineKeyboardButton(
            text="⬅️ Назад к оригиналу",
            callback_data=f"show_original:{original_code}"
        )])
        
        return InlineKeyboardMarkup(inline_keyboard=keyboard)


class PaginationKeyboard:
    """Клавиатура для пагинации"""
    
    @staticmethod
    def create(
        current_page: int,
        total_pages: int,
        callback_prefix: str = "search"
    ) -> InlineKeyboardMarkup:
        """
        клавиатура для пагинации
        """
        if total_pages <= 1:
            return InlineKeyboardMarkup(inline_keyboard=[])
        
        buttons = []
        row = []

        if current_page > 0:
            row.append(InlineKeyboardButton(
                text="⬅️",
                callback_data=f"{callback_prefix}_page:{current_page - 1}"
            ))
        
        # Номер текущей страницы
        row.append(InlineKeyboardButton(
            text=f"{current_page + 1}/{total_pages}",
            callback_data=f"{callback_prefix}_page:{current_page}"
        ))
        
        if current_page < total_pages - 1:
            row.append(InlineKeyboardButton(
                text="➡️",
                callback_data=f"{callback_prefix}_page:{current_page + 1}"
            ))
        
        buttons.append(row)
        
        # Кнопка "Назад к поиску"
        buttons.append([InlineKeyboardButton(
            text="🔍 Новый поиск",
            callback_data="search_new"
        )])
        
        return InlineKeyboardMarkup(inline_keyboard=buttons)
    
    @staticmethod
    def create_simple(
        current_page: int,
        total_pages: int,
        base_callback: str = "page"
    ) -> InlineKeyboardMarkup:
        """
        Упрощённая пагинация только с кнопками назад/вперёд
        """
        if total_pages <= 1:
            return InlineKeyboardMarkup(inline_keyboard=[])
        
        row = []
        
        if current_page > 0:
            row.append(InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data=f"{base_callback}:{current_page - 1}"
            ))
        
        row.append(InlineKeyboardButton(
            text=f"Стр. {current_page + 1}/{total_pages}",
            callback_data=f"{base_callback}:info"
        ))
        
        if current_page < total_pages - 1:
            row.append(InlineKeyboardButton(
                text="Вперёд ➡️",
                callback_data=f"{base_callback}:{current_page + 1}"
            ))
        
        return InlineKeyboardMarkup(inline_keyboard=[row])
