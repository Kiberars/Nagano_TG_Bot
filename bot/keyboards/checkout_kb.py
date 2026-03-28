from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder


def cancel_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="❌ Отмена")
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)


def confirm_order_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="💳 Оплатить", callback_data="pay_order")
    builder.button(text="✏️ Изменить", callback_data="edit_order")
    builder.button(text="❌ Отмена", callback_data="cancel_order")
    builder.adjust(1)
    return builder.as_markup()


def payment_link_keyboard(url: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="💳 Оплатить онлайн", url=url)
    builder.button(text="❌ Отменить заказ", callback_data="cancel_order")
    builder.adjust(1)
    return builder.as_markup()


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="🍱 Меню")
    builder.button(text="🛒 Корзина")
    builder.button(text="📋 Мои заказы")
    builder.button(text="📞 Контакты")
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)


def admin_order_keyboard(order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Принят в работу", callback_data=f"admin_status:{order_id}:IN_PROGRESS")
    builder.button(text="🚴 Передан курьеру", callback_data=f"admin_status:{order_id}:DELIVERED")
    builder.button(text="✔️ Доставлен", callback_data=f"admin_status:{order_id}:DELIVERED")
    builder.button(text="❌ Отменить", callback_data=f"admin_status:{order_id}:CANCELLED")
    builder.adjust(2)
    return builder.as_markup()
