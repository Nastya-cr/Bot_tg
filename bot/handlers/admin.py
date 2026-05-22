from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from bot.database import Database
from bot.utils import is_admin, is_admin_callback
from bot.config import Config

router = Router(name="admin")


@router.message(Command("admin"))
@is_admin()
async def cmd_admin(message: Message, db: Database):
    """Панель администратора"""
    # Считаем заявки
    pending = await db.get_pending_requests()
    
    text = "⚙️ <b>Панель администратора</b>\n\n"
    text += f"👥 Админы: {len(Config.ADMIN_IDS)}\n"
    text += f"📋 Ожидают подтверждения: {len(pending)}\n\n"
    text += "Команды:\n"
    text += "/requests - показать заявки\n"
    text += "/users - список пользователей\n"
    text += "/help - помощь"
    
    builder = InlineKeyboardBuilder()
    if pending:
        builder.button(text=f"📋 Заявки ({len(pending)})", callback_data="admin_requests")
    builder.button(text="👥 Пользователи", callback_data="admin_users")
    builder.adjust(1)
    
    await message.answer(text, reply_markup=builder.as_markup())


@router.message(Command("requests"))
@is_admin()
async def cmd_requests(message: Message, db: Database):
    """Показать заявки на доступ"""
    await _show_requests(message, db)


async def _show_requests(message: Message, db: Database):
    """Показать заявки на доступ (без проверки прав)"""
    pending = await db.get_pending_requests()
    
    if not pending:
        await message.answer("✅ Нет ожидающих заявок")
        return
    
    text = f"📋 <b>Заявки на доступ</b> ({len(pending)}):\n\n"
    
    for req in pending[:10]:  # Показываем до 10
        name = req.get('first_name', '') + ' ' + (req.get('last_name', '') or '')
        username = req.get('username', '')
        name = name.strip() or "Без имени"
        
        text += f"<b>ID:</b> <code>{req['telegram_id']}</code>\n"
        text += f"👤 {name}"
        if username:
            text += f" (@{username})"
        text += f"\n🕓 {req['created_at']}\n\n"
    
    if len(pending) > 10:
        text += f"... и ещё {len(pending) - 10} заявок\n"
    
    builder = InlineKeyboardBuilder()
    for req in pending[:10]:
        name = req.get('first_name', '') or req.get('telegram_id', '')
        builder.button(
            text=f"✅ {name}",
            callback_data=f"admin_approve:{req['id']}"
        )
        builder.button(
            text=f"❌",
            callback_data=f"admin_decline:{req['id']}"
        )
    builder.adjust(2)
    
    await message.answer(text, reply_markup=builder.as_markup())

@router.message(Command("users"))
@is_admin()
async def cmd_users(message: Message, db: Database):
    users = await db.get_all_users()
    
    text = f"👥 <b>Пользователи</b> ({len(users)}):\n\n"
    
    for user in users[:20]:
        name = user.get('first_name', '') + ' ' + (user.get('last_name', '') or '')
        name = name.strip() or "Без имени"
        approved = "✅" if user.get('is_approved') else "⏳"
        
        text += f"{approved} <code>{user['telegram_id']}</code> - {name}"
        if user.get('username'):
            text += f" (@{user['username']})"
        text += "\n"
    
    if len(users) > 20:
        text += f"\n... и ещё {len(users) - 20} пользователей"
    
    await message.answer(text)


@router.callback_query(F.data.startswith("admin_approve:"))
@is_admin_callback()
async def cb_approve(callback: CallbackQuery, db: Database):
    """Одобрить заявку"""
    request_id = int(callback.data.split(":")[1])
    
    success = await db.review_request(request_id, approved=True, reviewer_id=callback.from_user.id)
    
    if success:
        await callback.answer("✅ Пользователь одобрен", show_alert=True)
        
        # Отправляем уведомление пользователю
        try:
            req = await db._connection.execute(
                "SELECT telegram_id FROM access_requests WHERE id = ?",
                (request_id,)
            )
            row = await req.fetchone()
            if row:
                await callback.bot.send_message(
                    row[0],
                    "✅ <b>Ваша заявка одобрена!</b>\n\n"
                    "Теперь у вас есть доступ к боту.\n"
                    "Нажмите /start для начала работы."
                )
        except Exception:
            pass
        
        # Обновляем сообщение админа
        await _show_requests(callback.message, db)
    else:
        await callback.answer("❌ Ошибка при одобрении", show_alert=True)


@router.callback_query(F.data.startswith("admin_decline:"))
@is_admin_callback()
async def cb_decline(callback: CallbackQuery, db: Database):
    """Отклонить заявку"""
    request_id = int(callback.data.split(":")[1])
    
    success = await db.review_request(request_id, approved=False, reviewer_id=callback.from_user.id)
    
    if success:
        await callback.answer("❌ Заявка отклонена", show_alert=True)
        
        # Отправляем уведомление пользователю
        try:
            req = await db._connection.execute(
                "SELECT telegram_id FROM access_requests WHERE id = ?",
                (request_id,)
            )
            row = await req.fetchone()
            if row:
                await callback.bot.send_message(
                    row[0],
                    "❌ <b>Заявка отклонена</b>\n\n"
                    "Обратитесь к администратору для уточнения деталей."
                )
        except Exception:
            pass
        
        # Обновляем сообщение админа
        await _show_requests(callback.message, db)
    else:
        await callback.answer("❌ Ошибка при отклонении", show_alert=True)


@router.callback_query(F.data == "admin_requests")
@is_admin_callback()
async def cb_admin_requests(callback: CallbackQuery, db: Database):
    """Кнопка заявки из админ панели"""
    await callback.message.delete()
    await _show_requests(callback.message, db)


@router.callback_query(F.data == "admin_users")
@is_admin_callback()
async def cb_admin_users(callback: CallbackQuery, db: Database):
    """Список пользователей"""
    users = await db.get_all_users()
    
    text = f"👥 <b>Пользователи</b> ({len(users)}):\n\n"
    
    for user in users[:20]:
        name = user.get('first_name', '') + ' ' + (user.get('last_name', '') or '')
        name = name.strip() or "Без имени"
        approved = "✅" if user.get('is_approved') else "⏳"
        
        text += f"{approved} <code>{user['telegram_id']}</code> - {name}"
        if user.get('username'):
            text += f" (@{user['username']})"
        text += "\n"
    
    if len(users) > 20:
        text += f"\n... и ещё {len(users) - 20} пользователей"
    
    builder = InlineKeyboardBuilder()
    builder.button(text="🔄 Обновить", callback_data="admin_users")
    builder.button(text="⬅️ Назад", callback_data="admin_back")
    builder.adjust(2)
    
    await callback.message.answer(text, reply_markup=builder.as_markup())


@router.callback_query(F.data == "admin_back")
@is_admin_callback()
async def cb_admin_back(callback: CallbackQuery):
    """Назад в админ панель"""
    await callback.message.delete()
    from bot.handlers.admin import cmd_admin
    # Импортируем здесь чтобы избежать циклического импорта
    # Просто покажем текст
    await callback.message.answer("⚙️ Панель администратора\n\nИспользуйте /admin")
