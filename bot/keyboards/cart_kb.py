from typing import List

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.database.models import CartItem


def cart_keyboard(items: List[CartItem]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    for item in items:
        if not item.product:
            continue
        product_name = item.product.name[:20]
        builder.row(
            InlineKeyboardButton(text=f"  {product_name} × {item.quantity}", callback_data="noop"),
        )
        builder.row(
            InlineKeyboardButton(text="➕", callback_data=f"cart_inc:{item.id}"),
            InlineKeyboardButton(text="➖", callback_data=f"cart_dec:{item.id}"),
            InlineKeyboardButton(text="🗑️ Удалить", callback_data=f"cart_del:{item.id}"),
        )

    builder.row(
        InlineKeyboardButton(text="🗑️ Очистить корзину", callback_data="cart_clear_confirm"),
    )
    builder.row(
        InlineKeyboardButton(text="✅ Оформить заказ", callback_data="checkout"),
    )
    builder.row(
        InlineKeyboardButton(text="🍱 Продолжить выбор", callback_data="categories"),
    )

    return builder.as_markup()


def cart_clear_confirm_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Да, очистить", callback_data="cart_clear_yes")
    builder.button(text="❌ Отмена", callback_data="open_cart")
    builder.adjust(2)
    return builder.as_markup()


def empty_cart_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🍱 Открыть меню", callback_data="categories")
    return builder.as_markup()
