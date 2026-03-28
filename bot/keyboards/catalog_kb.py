from typing import List

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.database.models import Category, Product


def categories_keyboard(categories: List[Category]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(
            text=f"{cat.emoji} {cat.name}",
            callback_data=f"cat:{cat.id}:0",
        )
    builder.adjust(2)
    return builder.as_markup()


def products_keyboard(
    products: List[Product],
    category_id: int,
    page: int,
    total: int,
    page_size: int = 5,
    cart_count: int = 0,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    for product in products:
        builder.button(
            text=f"{product.name} — {int(product.price)} ₽",
            callback_data=f"product:{product.id}",
        )
        builder.button(
            text="➕ В корзину",
            callback_data=f"add_to_cart:{product.id}:{category_id}:{page}",
        )

    builder.adjust(2)

    total_pages = (total + page_size - 1) // page_size
    nav_row: List[InlineKeyboardButton] = []

    if page > 0:
        nav_row.append(
            InlineKeyboardButton(text="← Назад", callback_data=f"cat:{category_id}:{page - 1}")
        )

    nav_row.append(
        InlineKeyboardButton(
            text=f"Стр. {page + 1}/{total_pages}",
            callback_data="noop",
        )
    )

    if (page + 1) * page_size < total:
        nav_row.append(
            InlineKeyboardButton(text="Вперёд →", callback_data=f"cat:{category_id}:{page + 1}")
        )

    builder.row(*nav_row)

    cart_text = f"🛒 Корзина ({cart_count} поз.)" if cart_count > 0 else "🛒 Корзина"
    builder.row(InlineKeyboardButton(text=cart_text, callback_data="open_cart"))
    builder.row(InlineKeyboardButton(text="◀️ К категориям", callback_data="categories"))

    return builder.as_markup()


def back_to_categories_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ К категориям", callback_data="categories")
    return builder.as_markup()
