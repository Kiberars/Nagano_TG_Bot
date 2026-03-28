import structlog
from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.repo.cart import CartRepo
from bot.database.repo.product import ProductRepo
from bot.keyboards.catalog_kb import (
    back_to_categories_keyboard,
    categories_keyboard,
    products_keyboard,
)

logger = structlog.get_logger()
router = Router()

PAGE_SIZE = 5


async def show_categories(target, session: AsyncSession) -> None:
    repo = ProductRepo(session)
    categories = await repo.get_all_categories()
    if not categories:
        if isinstance(target, Message):
            await target.answer("Каталог пока пуст 😔")
        else:
            await target.message.edit_text("Каталог пока пуст 😔")
        return

    text = "🍱 <b>Выберите категорию:</b>"
    kb = categories_keyboard(categories)

    if isinstance(target, Message):
        await target.answer(text, parse_mode="HTML", reply_markup=kb)
    else:
        try:
            await target.message.edit_text(text, parse_mode="HTML", reply_markup=kb)
        except Exception:
            await target.message.answer(text, parse_mode="HTML", reply_markup=kb)


@router.message(lambda m: m.text == "🍱 Меню")
async def menu_button(message: Message, session: AsyncSession) -> None:
    await show_categories(message, session)


@router.callback_query(F.data == "categories")
async def cb_categories(call: CallbackQuery, session: AsyncSession) -> None:
    await call.answer()
    await show_categories(call, session)


@router.callback_query(F.data.startswith("cat:"))
async def cb_category(call: CallbackQuery, session: AsyncSession) -> None:
    await call.answer()
    try:
        _, cat_id_str, page_str = call.data.split(":")
        category_id = int(cat_id_str)
        page = int(page_str)
    except ValueError:
        await call.message.answer("Ошибка навигации.")
        return

    product_repo = ProductRepo(session)
    cart_repo = CartRepo(session)

    category = await product_repo.get_category_by_id(category_id)
    if not category:
        await call.message.answer("Категория не найдена.")
        return

    total = await product_repo.count_products_by_category(category_id)
    products = await product_repo.get_products_by_category(category_id, offset=page * PAGE_SIZE, limit=PAGE_SIZE)

    if not products:
        await call.message.edit_text(
            f"{category.emoji} <b>{category.name}</b>\n\nПозиции временно недоступны.",
            parse_mode="HTML",
            reply_markup=back_to_categories_keyboard(),
        )
        return

    cart_count = await cart_repo.get_cart_items_count(call.from_user.id)
    kb = products_keyboard(products, category_id, page, total, PAGE_SIZE, cart_count)

    text = f"{category.emoji} <b>{category.name}</b> — {total} поз."
    try:
        await call.message.edit_text(text, parse_mode="HTML", reply_markup=kb)
    except Exception:
        await call.message.answer(text, parse_mode="HTML", reply_markup=kb)


@router.callback_query(F.data.startswith("add_to_cart:"))
async def cb_add_to_cart(call: CallbackQuery, session: AsyncSession) -> None:
    try:
        parts = call.data.split(":")
        product_id = int(parts[1])
        category_id = int(parts[2])
        page = int(parts[3])
    except (ValueError, IndexError):
        await call.answer("Ошибка добавления.", show_alert=True)
        return

    cart_repo = CartRepo(session)
    product_repo = ProductRepo(session)

    product = await product_repo.get_product_by_id(product_id)
    if not product or not product.is_available:
        await call.answer("Товар недоступен.", show_alert=True)
        return

    await cart_repo.add_item(
        telegram_id=call.from_user.id,
        product_id=product_id,
        username=call.from_user.username,
        full_name=call.from_user.full_name,
    )
    cart_count = await cart_repo.get_cart_items_count(call.from_user.id)
    await call.answer(f"✅ {product.name} добавлен в корзину!")

    # Refresh the products page with updated cart count
    total = await product_repo.count_products_by_category(category_id)
    products = await product_repo.get_products_by_category(category_id, offset=page * PAGE_SIZE, limit=PAGE_SIZE)
    category = await product_repo.get_category_by_id(category_id)
    kb = products_keyboard(products, category_id, page, total, PAGE_SIZE, cart_count)
    text = f"{category.emoji} <b>{category.name}</b> — {total} поз."
    try:
        await call.message.edit_reply_markup(reply_markup=kb)
    except Exception:
        pass


@router.callback_query(F.data == "noop")
async def cb_noop(call: CallbackQuery) -> None:
    await call.answer()
