import re

import structlog
from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.repo.cart import CartRepo
from bot.database.repo.order import OrderRepo
from bot.keyboards.cart_kb import empty_cart_keyboard
from bot.keyboards.checkout_kb import (
    cancel_keyboard,
    confirm_order_keyboard,
    main_menu_keyboard,
)

logger = structlog.get_logger()
router = Router()

PHONE_RE = re.compile(r"^\+?7\d{10}$")


class CheckoutStates(StatesGroup):
    WaitingName = State()
    WaitingPhone = State()
    WaitingAddress = State()
    WaitingComment = State()
    Confirm = State()


@router.callback_query(F.data == "checkout")
async def cb_checkout_start(call: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    await call.answer()
    repo = CartRepo(session)
    cart = await repo.get_cart(call.from_user.id)

    if not cart or not cart.items:
        await call.message.edit_text("🛒 Ваша корзина пуста.", reply_markup=empty_cart_keyboard())
        return

    await state.set_state(CheckoutStates.WaitingName)
    await call.message.answer(
        "📝 <b>Оформление заказа</b>\n\nШаг 1/4: Введите ваше имя:",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )


@router.message(StateFilter(CheckoutStates.WaitingName))
async def process_name(message: Message, state: FSMContext) -> None:
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("❌ Оформление отменено.", reply_markup=main_menu_keyboard())
        return

    name = message.text.strip()
    if len(name) < 2:
        await message.answer("Пожалуйста, введите корректное имя (минимум 2 символа).")
        return

    await state.update_data(customer_name=name)
    await state.set_state(CheckoutStates.WaitingPhone)
    await message.answer(
        "📱 Шаг 2/4: Введите ваш номер телефона:\n<i>Формат: +79001234567</i>",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )


@router.message(StateFilter(CheckoutStates.WaitingPhone))
async def process_phone(message: Message, state: FSMContext) -> None:
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("❌ Оформление отменено.", reply_markup=main_menu_keyboard())
        return

    phone = message.text.strip().replace(" ", "").replace("-", "")
    if not PHONE_RE.match(phone):
        await message.answer(
            "❌ Некорректный номер телефона.\nВведите в формате: <b>+79001234567</b>",
            parse_mode="HTML",
        )
        return

    await state.update_data(customer_phone=phone)
    await state.set_state(CheckoutStates.WaitingAddress)
    await message.answer(
        "📍 Шаг 3/4: Введите адрес доставки:\n<i>Улица, дом, квартира</i>",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )


@router.message(StateFilter(CheckoutStates.WaitingAddress))
async def process_address(message: Message, state: FSMContext) -> None:
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("❌ Оформление отменено.", reply_markup=main_menu_keyboard())
        return

    address = message.text.strip()
    if len(address) < 5:
        await message.answer("Пожалуйста, введите полный адрес доставки.")
        return

    await state.update_data(delivery_address=address)
    await state.set_state(CheckoutStates.WaitingComment)
    await message.answer(
        "💬 Шаг 4/4: Добавьте комментарий к заказу или нажмите «Пропустить»:",
        reply_markup=cancel_keyboard(),
    )


@router.message(StateFilter(CheckoutStates.WaitingComment))
async def process_comment(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("❌ Оформление отменено.", reply_markup=main_menu_keyboard())
        return

    comment = None if message.text.lower() in ("пропустить", "-", ".") else message.text.strip()
    await state.update_data(comment=comment)
    await state.set_state(CheckoutStates.Confirm)

    data = await state.get_data()
    cart_repo = CartRepo(session)
    cart = await cart_repo.get_cart(message.from_user.id)
    total = await cart_repo.get_cart_total(message.from_user.id)

    lines = ["📋 <b>Подтверждение заказа</b>\n"]
    lines.append(f"👤 Имя: {data['customer_name']}")
    lines.append(f"📱 Телефон: {data['customer_phone']}")
    lines.append(f"📍 Адрес: {data['delivery_address']}")
    if comment:
        lines.append(f"💬 Комментарий: {comment}")

    lines.append("\n🛒 <b>Состав заказа:</b>")
    for item in cart.items:
        if item.product:
            subtotal = item.product.price * item.quantity
            lines.append(f"• {item.product.name} × {item.quantity} — {int(subtotal)} ₽")

    lines.append(f"\n💰 <b>Итого: {int(total)} ₽</b>")

    await message.answer(
        "\n".join(lines),
        parse_mode="HTML",
        reply_markup=confirm_order_keyboard(),
    )


@router.callback_query(F.data == "cancel_order")
async def cb_cancel_order(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await call.answer("❌ Заказ отменён")
    await call.message.edit_text("❌ Заказ отменён.")
    await call.message.answer("Главное меню:", reply_markup=main_menu_keyboard())


@router.callback_query(F.data == "edit_order")
async def cb_edit_order(call: CallbackQuery, state: FSMContext) -> None:
    await call.answer()
    await state.set_state(CheckoutStates.WaitingName)
    await call.message.answer(
        "✏️ Начнём заново.\n\nШаг 1/4: Введите ваше имя:",
        reply_markup=cancel_keyboard(),
    )


@router.message(lambda m: m.text == "📋 Мои заказы")
async def my_orders(message: Message, session: AsyncSession) -> None:
    repo = OrderRepo(session)
    orders = await repo.get_orders_by_telegram_id(message.from_user.id)

    if not orders:
        await message.answer("У вас ещё нет заказов.", reply_markup=main_menu_keyboard())
        return

    lines = ["📋 <b>Ваши последние заказы:</b>\n"]
    for order in orders[:5]:
        status_emoji = {
            "NEW": "🆕",
            "PAID": "✅",
            "IN_PROGRESS": "🔄",
            "DELIVERED": "✔️",
            "CANCELLED": "❌",
        }.get(order.status.value, "❓")
        lines.append(
            f"{status_emoji} Заказ #{order.id} — {int(order.total_amount)} ₽\n"
            f"   {order.created_at.strftime('%d.%m.%Y %H:%M')}"
        )

    await message.answer("\n".join(lines), parse_mode="HTML")
