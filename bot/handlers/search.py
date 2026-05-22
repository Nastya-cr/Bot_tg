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
from ..services.base import normalize_article
from ..config import Config

router = Router(name="search")
logger = logging.getLogger(__name__)

RESULT_EXACT = "exact"
RESULT_ANALOG = "analog"
RESULT_IRRELEVANT = "irrelevant"

PROVIDER_LABELS = {
    "ETSP": "ETSP/Omega",
    "TMTR": "TMTR",
}

RESULT_LABELS = {
    RESULT_EXACT: "✅ Точное совпадение",
    RESULT_ANALOG: "🔁 Аналог",
}


class SearchStates(StatesGroup):
    """Состояния для поиска запчастей"""
    waiting_for_article = State()


def _quantity_value(quantity) -> int:
    if isinstance(quantity, str):
        if ">" in quantity:
            return 100
        return int(quantity) if quantity.isdigit() else 0
    try:
        return int(quantity or 0)
    except (TypeError, ValueError):
        return 0


def _format_price(price) -> str:
    try:
        return f"{float(price):,.2f} ₽"
    except (TypeError, ValueError):
        return str(price)


def _price_value(price) -> float:
    try:
        return float(price or 0)
    except (TypeError, ValueError):
        return 0


def _classify_part(part: dict, provider: str, query_norm: str) -> str:
    article_norm = normalize_article(part.get("article", ""))
    provider_marks_analog = bool(part.get("is_analog"))

    # ETSP/Omega не режем по строгому сравнению артикула.
    # Omega может вернуть 8517013 вместо 8517013SX, но это всё равно результат Omega.
    if provider == "ETSP":
        if provider_marks_analog:
            return RESULT_ANALOG
        return RESULT_EXACT

    # TMTR проверяем строго.
    if article_norm and article_norm == query_norm:
        return RESULT_EXACT

    if provider_marks_analog:
        return RESULT_ANALOG

    return RESULT_IRRELEVANT

def _prepare_part(part, provider: str, query_norm: str) -> dict:
    part_dict = part.__dict__.copy()
    extra_data = dict(part.extra_data or {})
    extra_data["provider"] = provider
    part_dict["extra_data"] = extra_data
    part_dict["article_normalized"] = normalize_article(part_dict.get("article", ""))

    result_type = _classify_part(part_dict, provider, query_norm)
    part_dict["result_type"] = result_type
    part_dict["exact_match"] = result_type == RESULT_EXACT
    if result_type == RESULT_ANALOG:
        part_dict["is_analog"] = True
    return part_dict

def _collect_provider_parts(search_result, provider: str, query_norm: str, seen: set):
    stats = {"raw": 0, "exact": 0, "analog": 0, "filtered": 0}
    parts = []

    if not search_result:
        logger.info("%s result is None", provider)
        return parts, stats

    if not search_result.success:
        logger.info(
            "%s result failed: error=%s",
            provider,
            search_result.error_message
        )
        return parts, stats

    if not search_result.parts:
        logger.info("%s result has no parts", provider)
        return parts, stats

    stats["raw"] = len(search_result.parts)

    for part in search_result.parts:
        part_dict = _prepare_part(part, provider, query_norm)
        extra_data = part_dict.get("extra_data", {})

        key = (
            provider,
            part_dict.get("article_normalized", ""),
            part_dict.get("manufacturer", ""),
            part_dict.get("name", ""),
            extra_data.get("stock_identifier"),
            extra_data.get("stock_name"),
            part_dict.get("price"),
        )

        if key in seen:
            continue

        seen.add(key)

        result_type = part_dict.get("result_type")

        # ВАЖНО: Omega не отбрасываем как irrelevant.
        # Если Omega вернула деталь, показываем ее.
        if provider == "ETSP" and result_type == RESULT_IRRELEVANT:
            result_type = RESULT_ANALOG if part_dict.get("is_analog") else RESULT_EXACT
            part_dict["result_type"] = result_type
            part_dict["exact_match"] = result_type == RESULT_EXACT

        # Строго фильтруем только TMTR и остальные провайдеры.
        if result_type == RESULT_IRRELEVANT:
            stats["filtered"] += 1
            continue

        stats[result_type] += 1
        parts.append(part_dict)

    logger.info(
        "%s collected: raw=%d displayed=%d exact=%d analog=%d filtered=%d",
        provider,
        stats["raw"],
        len(parts),
        stats["exact"],
        stats["analog"],
        stats["filtered"]
    )

    return parts, stats


def _sort_parts(parts: list) -> list:
    type_rank = {RESULT_EXACT: 0, RESULT_ANALOG: 1}

    def sort_key(part):
        quantity = _quantity_value(part.get("quantity", 0))
        return (
            type_rank.get(part.get("result_type"), 9),
            0 if quantity > 0 else 1,
            -quantity,
            part.get("extra_data", {}).get("provider", ""),
            part.get("manufacturer", ""),
            part.get("article", ""),
        )

    return sorted(parts, key=sort_key)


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

    query_norm = normalize_article(article)

    if not article or not query_norm:
        await message.answer("❌ Введите корректный артикул")
        return

    if len(query_norm) < 4 or (query_norm.isdigit() and len(query_norm) < 5):
        await message.answer(
            "❌ Артикул слишком короткий для достоверного поиска.\n\n"
            "Введите полный артикул детали.\n"
            "Например: <code>4326030001</code> или <code>85-17013-SX</code>."
        )
        await state.clear()
        return

    logger.info("Search query received: original=%r normalized=%s", article, query_norm)

    progress_msg = await message.answer(
        f"🔎 Ищу запчасть: <code>{article}</code>\n\n⏳ Пожалуйста, подождите..."
    )

    try:
        etsp_results = None
        tmtr_results = None

        etsp_provider = get_etsp_provider()
        try:
            if not etsp_provider.hash_session:
                await etsp_provider.connect()
            etsp_results = await etsp_provider.search_parts(article)
        except Exception as e:
            logger.error(f"ETSP search error: {e}")

        tmtr_provider = get_tmtr_provider()
        try:
            tmtr_results = await tmtr_provider.search_parts(article)
        except Exception as e:
            logger.error(f"TMTR search error: {e}")

        try:
            await progress_msg.delete()
        except Exception:
            pass

        seen_article_provider = set()
        etsp_parts, etsp_stats = _collect_provider_parts(
            etsp_results,
            "ETSP",
            query_norm,
            seen_article_provider
        )
        tmtr_parts, tmtr_stats = _collect_provider_parts(
            tmtr_results,
            "TMTR",
            query_norm,
            seen_article_provider
        )

        all_parts = _sort_parts(etsp_parts + tmtr_parts)
        etsp_count = len(etsp_parts)
        tmtr_count = len(tmtr_parts)
        exact_count = sum(1 for p in all_parts if p.get("result_type") == RESULT_EXACT)
        analog_count = sum(1 for p in all_parts if p.get("result_type") == RESULT_ANALOG)
        filtered_count = etsp_stats["filtered"] + tmtr_stats["filtered"]

        logger.info(
            "ETSP filtering: raw=%d exact=%d analog=%d filtered_irrelevant=%d",
            etsp_stats["raw"],
            etsp_stats["exact"],
            etsp_stats["analog"],
            etsp_stats["filtered"]
        )
        logger.info(
            "TMTR filtering: raw=%d exact=%d analog=%d filtered_irrelevant=%d",
            tmtr_stats["raw"],
            tmtr_stats["exact"],
            tmtr_stats["analog"],
            tmtr_stats["filtered"]
        )
        logger.info(
            "Search result summary: query=%r normalized=%s displayed=%d exact=%d analog=%d filtered_irrelevant=%d",
            article,
            query_norm,
            len(all_parts),
            exact_count,
            analog_count,
            filtered_count
        )

        if not all_parts:
            details = ""
            if filtered_count > 0:
                details = f"\n\nОтфильтровано нерелевантных результатов: {filtered_count}."
            await message.answer(
                f"❌ По артикулу <code>{article}</code> ничего не найдено.\n\n"
                f"Точных совпадений или надежных аналогов нет."
                f"{details}\n\n"
                f"Проверьте правильность артикула."
            )
            await state.clear()
            return

        await state.update_data(
            article=article,
            article_normalized=query_norm,
            parts=all_parts,
            etsp_count=etsp_count,
            tmtr_count=tmtr_count,
            exact_count=exact_count,
            analog_count=analog_count,
            filtered_count=filtered_count
        )

        user = await db.get_user(message.from_user.id)
        if not user and message.from_user.id in Config.ADMIN_IDS:
            await db.add_user(
                telegram_id=message.from_user.id,
                username=message.from_user.username,
                first_name=message.from_user.first_name,
                last_name=message.from_user.last_name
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
            for analog in etsp_results.parts:
                if analog.is_analog and analog.article:
                    await db.add_analogue(
                        original_article=article,
                        analogue_article=analog.article,
                        provider="ETSP"
                    )

        await show_search_page(message, state, page=0)
        await state.set_state(None)
        await message.answer("Поиск запчасти завершён", reply_markup=MainKeyboard.create_stop_search())

    except Exception as e:
        try:
            await progress_msg.delete()
        except Exception:
            pass
        await message.answer(f"❌ Ошибка: {e}\n\nПопробуйте позже.")
        await state.clear()

async def show_search_page(message: Message, state: FSMContext, page: int = 0):
    """Показать страницу результатов поиска"""
    data = await state.get_data()
    parts = data.get("parts", [])
    article = data.get("article", "")
    etsp_count = data.get("etsp_count", 0)
    tmtr_count = data.get("tmtr_count", 0)
    exact_count = data.get("exact_count", 0)
    analog_count = data.get("analog_count", 0)
    
    if not parts:
        return

    settings = data.get("settings", {})
    PAGE_SIZE = settings.get("page_size", Config.PAGE_SIZE)
    total_pages = (len(parts) - 1) // PAGE_SIZE + 1

    start_idx = page * PAGE_SIZE
    end_idx = min(start_idx + PAGE_SIZE, len(parts))
    page_parts = parts[start_idx:end_idx]

    text = f"🔍 Результаты поиска: {article}\n"
    text += f"📊 Найдено: {len(parts)} шт."
    if exact_count > 0:
        text += f" | Точных: {exact_count}"
    if analog_count > 0:
        text += f" | Аналогов: {analog_count}"
    if etsp_count > 0:
        text += f" | ETSP/Omega: {etsp_count}"
    if tmtr_count > 0:
        text += f" | TMTR: {tmtr_count}"
    text += f" | Страница {page + 1}/{total_pages}\n"
    text += "\n"
    
    display_parts = page_parts
    
    idx = start_idx + 1
    for part in display_parts:
        provider = part.get('extra_data', {}).get('provider', 'ETSP')
        provider_label = f"[{PROVIDER_LABELS.get(provider, provider)}]"
        provider_icon = '🔵' if provider == 'ETSP' else '🟢'
        result_type = part.get("result_type", RESULT_ANALOG if part.get("is_analog") else RESULT_EXACT)
        result_label = RESULT_LABELS.get(result_type, "ℹ️ Результат")

        name = part.get('name', 'N/A')
        article_code = part.get('article', '')
        
        text += f"{idx}. {provider_icon} {provider_label} {result_label}\n"
        idx += 1
        if name:
            text += f"   🔧 {name}\n"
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
                if not storages:
                    for r in remains[:3]:
                        storage = r.get('StorageName', 'Склад')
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
                        if _price_value(offer['price']) > 0:
                            text += f"      🏭 {offer['manufacturer']}\n"
                            text += f"          💰 {_format_price(offer['price'])} | {offer['status']}\n"
            elif _price_value(price) > 0:
                text += f"   💰 {_format_price(price)}"
                if _quantity_value(quantity) > 0:
                    text += f" | {quantity} шт."
                text += "\n"
        else:
            if _price_value(price) > 0:
                text += f"   💰 Цена: {_format_price(price)}\n"
            if _quantity_value(quantity) > 0:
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
    data = await state.get_data()
    settings = data.get('settings')
    await state.clear()
    if settings:
        await state.update_data(settings=settings)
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
async def search_history(message: Message, db: Database, state: FSMContext):
    data = await state.get_data()
    settings = data.get('settings')
    await state.clear()
    if settings:
        await state.update_data(settings=settings)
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
