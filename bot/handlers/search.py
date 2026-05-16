import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from ..keyboards.reply import MainKeyboard
from ..database import Database
from ..services.etsp_provider import ETSPProvider
from ..services.tmtr_provider import TMTRProvider
from ..config import Config

router = Router(name="search")
logger = logging.getLogger(__name__)


class SearchStates(StatesGroup):
    """Состояния для поиска запчастей"""
    waiting_for_article = State()


# Глобальный экземпляр ETSP (чтобы не создавать каждый раз)
_etsp_provider: ETSPProvider = None
_tmtr_provider: TMTRProvider = None


def get_etsp_provider() -> ETSPProvider:
    """Получить singleton экземпляр ETSP провайдера"""
    global _etsp_provider
    if _etsp_provider is None:
        _etsp_provider = ETSPProvider(
            login=Config.ETSP_LOGIN,
            password=Config.ETSP_PASSWORD
        )
    return _etsp_provider


def get_tmtr_provider() -> TMTRProvider:
    """Получить singleton экземпляр TMTR провайдера"""
    global _tmtr_provider
    if _tmtr_provider is None:
        _tmtr_provider = TMTRProvider(
            login=Config.TMTR_LOGIN,
            password=Config.TMTR_PASSWORD
        )
    return _tmtr_provider


@router.message(Command("search"))
async def cmd_search(message: Message, state: FSMContext):
    """Команда /search - начать поиск"""
    await message.answer(
        "🔍 Введите артикул запчасти для поиска:",
        reply_markup=MainKeyboard.create_cancel()
    )
    await state.set_state(SearchStates.waiting_for_article)


@router.message(F.text == "🔍 Поиск запчасти")
async def btn_search(message: Message, state: FSMContext):
    """Кнопка поиска запчастей"""
    await message.answer(
        "🔍 Введите артикул запчасти:",
        reply_markup=MainKeyboard.create_cancel()
    )
    await state.set_state(SearchStates.waiting_for_article)


@router.message(SearchStates.waiting_for_article)
async def process_article(message: Message, state: FSMContext, db: Database):
    """Обработка введённого артикула - поиск в ETSP и TMTR"""
    if message.from_user.id not in Config.ADMIN_IDS:
        user = await db.get_user(message.from_user.id)
        if not user or not user.get('is_approved'):
            await message.answer(
                "🔒 <b>Доступ ограничен</b>\n\n"
                "Ваша заявка ещё не одобрена администратором.\n"
                "Ожидайте подтверждения..."
            )
            await state.clear()
            return
    
    article = message.text.strip()

    if not article:
        await message.answer("❌ Введите корректный артикул")
        return

    progress_msg = await message.answer(
        f"🔎 Ищу запчасть: <code>{article}</code>\n\n⏳ Пожалуйста, подождите..."
    )

    try:
        etsp_provider = get_etsp_provider()
        etsp_results = None
        try:
            if not etsp_provider.hash_session:
                await etsp_provider.connect()
            etsp_results = await etsp_provider.search_parts(article)
        except Exception as e:
            logger.error(f"ETSP search error: {e}")

        tmtr_provider = get_tmtr_provider()
        tmtr_results = None
        try:
            tmtr_results = await tmtr_provider.search_parts(article)
        except Exception as e:
            logger.error(f"TMTR search error: {e}")

        try:
            await progress_msg.delete()
        except Exception:
            pass

        all_parts = []
        etsp_count = 0
        tmtr_count = 0
        seen_article_provider = set()
        if etsp_results and etsp_results.success and etsp_results.parts:
            logger.info(f"ETSP returned {len(etsp_results.parts)} results")
            for p in etsp_results.parts:
                p.extra_data['provider'] = 'ETSP'
                part_dict = p.__dict__
                key = (part_dict.get('article', ''), 'ETSP', part_dict.get('name', ''))
                if key not in seen_article_provider:
                    seen_article_provider.add(key)
                    logger.info(f"ETSP part: price={p.price}, quantity={p.quantity}")
                    all_parts.append(part_dict)
                    etsp_count += 1
        else:
            logger.info(f"ETSP returned no results. success={etsp_results.success if etsp_results else 'None'}")
        if tmtr_results and tmtr_results.success and tmtr_results.parts:
            logger.info(f"TMTR returned {len(tmtr_results.parts)} results")
            for p in tmtr_results.parts:
                p.extra_data['provider'] = 'TMTR'
                part_dict = p.__dict__
                key = (part_dict.get('article', ''), 'TMTR', part_dict.get('name', ''))
                if key not in seen_article_provider:
                    seen_article_provider.add(key)
                    all_parts.append(part_dict)
                    tmtr_count += 1
        else:
            logger.info(f"TMTR returned no results. success={tmtr_results.success if tmtr_results else 'None'}")

        if not all_parts:
            await message.answer(
                f"❌ По артикулу <code>{article}</code> ничего не найдено.\n\n"
                f"Проверьте правильность артикула."
            )
            await state.clear()
            return

        await state.update_data(
            article=article,
            parts=all_parts,
            etsp_count=etsp_count,
            tmtr_count=tmtr_count
        )

        user = await db.get_user(message.from_user.id)
        if user:
            await db.add_search(
                user_id=user["id"],
                query=article,
                provider="ETSP+TMTR",
                results_count=len(all_parts)
            )
        
        if etsp_results and etsp_results.success:
            analog_count = sum(1 for p in etsp_results.parts if p.is_analog)
            print(f"ETSP: всего {len(etsp_results.parts)} деталей, из них аналогов: {analog_count}")

        await show_search_page(message, state, page=0)

    except Exception as e:
        try:
            await progress_msg.delete()
        except Exception:
            pass
        await message.answer(f"❌ Ошибка: {e}\n\nПопробуйте позже.")
        await state.clear()


        # Сохраняем аналоги из ETSP
        if etsp_results and etsp_results.success:
            for analog in etsp_results.parts:
                if analog.is_analog and analog.article:
                    await db.add_analogue(
                        original_article=article,
                        analogue_article=analog.article,
                        provider="ETSP"
                    )

async def show_search_page(message: Message, state: FSMContext, page: int = 0):
    """Показать страницу результатов поиска"""
    data = await state.get_data()
    parts = data.get("parts", [])
    article = data.get("article", "")
    etsp_count = data.get("etsp_count", 0)
    tmtr_count = data.get("tmtr_count", 0)
    
    if not parts:
        return

    PAGE_SIZE = Config.PAGE_SIZE
    total_pages = (len(parts) - 1) // PAGE_SIZE + 1

    start_idx = page * PAGE_SIZE
    end_idx = min(start_idx + PAGE_SIZE, len(parts))
    page_parts = parts[start_idx:end_idx]

    text = f"🔍 Результаты поиска: {article}\n"
    text += f"📊 Найдено: {len(parts)} шт."
    if etsp_count > 0:
        text += f" | ОМЕГА: {etsp_count}"
    if tmtr_count > 0:
        text += f" | TMTR: {tmtr_count}"
    text += f" | Страница {page + 1}/{total_pages}\n"
    
    original_parts = [p for p in page_parts if not p.get('is_analog')]
    analog_parts = [p for p in page_parts if p.get('is_analog')]
    
    def sort_key(p):
        qty = p.get('quantity', 0)
        if isinstance(qty, str):
            qty = 100 if '>' in qty else int(qty) if qty.isdigit() else 0
        return (0 if qty > 0 else 1, -qty)
    
    original_parts.sort(key=sort_key)
    analog_parts.sort(key=sort_key)
    
    display_parts = original_parts + analog_parts
    
    idx = start_idx + 1
    for part in display_parts:
        provider = part.get('extra_data', {}).get('provider', 'ETSP')
        provider_label = '[ОМЕГА]' if provider == 'ETSP' else '[TMTR]'
        provider_icon = '🔵' if provider == 'ETSP' else '🟢'

        tipo = "🔄" if part.get("is_analog") else "✅"
        name = part.get('name', 'N/A')
        article_code = part.get('article', '')
        
        text += f"{idx}. {tipo} {provider_icon} {provider_label} {name}\n"
        idx += 1
        text += f"   📦 Артикул: {article_code}\n"
        
        manufacturer = part.get('manufacturer', '')
        if manufacturer:
            text += f"   🏭 {manufacturer}\n"

        price = part.get('price', 0)
        quantity = part.get('quantity', 0)
        
        if provider == 'ETSP':
            target_storages = ["подольск", "мкад 23", "мкад 32"]
            remains = part.get('extra_data', {}).get('remains', [])
            if remains:
                storages = {}
                for r in remains:
                    storage = r.get('StorageName', 'Склад')
                    storage_lower = storage.lower()
                    if any(t in storage_lower for t in target_storages):
                        if storage not in storages:
                            storages[storage] = []
                        storages[storage].append({
                            'manufacturer': r.get('ManufacturerName', 'Неизвестно'),
                            'price': r.get('Price', 0),
                            'status': r.get('RemainsStatusName', 'В наличии')
                        })
                
                for storage_name, offers in storages.items():
                    text += f"   📍 {storage_name}\n"
                    for offer in offers[:5]:
                        if offer['price'] > 0:
                            text += f"      🏭 {offer['manufacturer']}\n"
                            text += f"          💰 {offer['price']:,.2f} ₽ | {offer['status']}\n"
            elif price > 0:
                text += f"   💰 {price:,.2f} ₽"
                if quantity > 0:
                    text += f" | {quantity} шт."
                text += "\n"
        else:
            if price > 0:
                text += f"   💰 Цена: {price:,.2f} ₽\n"
            if quantity > 0:
                text += f"   📊 В наличии: {quantity} шт.\n"
            stock_name = part.get('extra_data', {}).get('stock_name', '')
            if stock_name:
                text += f"   📍 {stock_name}\n"

        note = part.get('extra_data', {}).get('note', '')
        if note:
            text += f"   📝 {note}\n"
        
        text += "\n"

    builder = InlineKeyboardBuilder()

    if page > 0:
        builder.button(text="⬅️ Назад", callback_data=f"search_page:{page - 1}")

    if page < total_pages - 1:
        builder.button(text="➡️ Вперёд", callback_data=f"search_page:{page + 1}")

    builder.button(text="🔍 Новый поиск", callback_data="search_new")
    builder.adjust(2, repeat=True)

    await message.answer(
        text,
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data == "search_new")
async def cb_search_new(callback: CallbackQuery, state: FSMContext):
    """Новый поиск"""
    await state.clear()
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.message.answer(
        "🔍 Введите артикул запчасти:",
        reply_markup=MainKeyboard.create_cancel()
    )
    await state.set_state(SearchStates.waiting_for_article)


@router.callback_query(F.data.startswith("search_page:"))
async def cb_search_page(callback: CallbackQuery, state: FSMContext):
    """Переключение страницы результатов"""
    page = int(callback.data.split(":")[1])

    # Удаляем предыдущее сообщение
    try:
        await callback.message.delete()
    except Exception:
        pass

    # Показываем новую страницу
    await show_search_page(callback.message, state, page)
    await callback.answer()

@router.message(F.text == "📋 История поиска")
async def search_history(message: Message, db: Database):
    user = await db.get_user(message.from_user.id)
    if not user:
        await message.answer("🔒 Доступ ограничен")
        return
    history = await db.get_search_history(user["id"])
    if not history:
        await message.answer("📋 История поиска пуста")
        return
    text = "📋 <b>История поиска</b>:\n\n"
    for h in history[:10]:
        text += f"🔍 <code>{h['query']}</code> — {h['results_count']} рез. ({h['created_at'][:10]})\n"
    await message.answer(text)

@router.message(F.text == "📋 История поиска")
async def search_history(message: Message, db: Database, state: FSMContext):
    await state.clear()
    if message.from_user.id in Config.ADMIN_IDS:
        user = await db.get_user(message.from_user.id)
        if not user:
            await db.add_user(
                telegram_id=message.from_user.id,
                username=message.from_user.username,
                first_name=message.from_user.first_name,
                last_name=message.from_user.last_name
            )
    else:
        user = await db.get_user(message.from_user.id)
        if not user or not user.get('is_approved'):
            await message.answer("🔒 Доступ ограничен")
            return
    user = await db.get_user(message.from_user.id)
    if not user:
        await message.answer("🔒 Ошибка получения данных")
        return
    history = await db.get_search_history(user["id"])
    if not history:
        await message.answer("📋 История поиска пуста")
        return
    text = "📋 <b>История поиска</b>:\n\n"
    for h in history[:10]:
        text += f"🔍 <code>{h['query']}</code> — {h['results_count']} рез. ({h['created_at'][:10]})\n"
    await message.answer(text)