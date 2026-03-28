from decimal import Decimal

import structlog
from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.repo.cart import CartRepo
from bot.keyboards.cart_kb import (
    cart_clear_confirm_keyboard,
    cart_keyboard,
    empty_cart_keyboard,
)

logger = structlog.get_logger()
router = Router()


def format_cart_text(items, total: Decimal) -> str:
    lines = ["🛒 <b>Ваша корзина:</b>\n"]
    for item in items:
        if not item.product:
            continue
        subtotal = item.product.price * item.quantity
        lines.append(f"• {item.product.name} × {item.quantity} — {int(subtotal)} ₽")
    lines.append(f"\n💰 <b>Итого: {int(total)} ₽</b>")
    return "\n".join(lines)


async def show_cart(target, session: AsyncSession) -> None:
    if isinstance(target, Message):
        user_id = target.from_user.id
    else:
        user_id = target.from_user.id

    repo = CartRepo(session)
    cart = await repo.get_cart(user_id)

    if not cart or not cart.items:
        text = "🛒 Ваша корзина пуста.\nДобавьте что-нибудь из меню!"
        kb = empty_cart_keyboard()
        if isinstance(target, Message):
            await target.answer(text, reply_markup=kb)
        else:
            try:
                await target.message.edit_text(text, reply_markup=kb)
            except Exception:
                await target.message.answer(text, reply_markup=kb)
        return

    total = await repo.get_cart_total(user_id)
    text = format_cart_text(cart.items, total)
    kb = cart_keyboard(cart.items)

    if isinstance(target, Message):
        await target.answer(text, parse_mode="HTML", reply_markup=kb)
    else:
        try:
            await target.message.edit_text(text, parse_mode="HTML", reply_markup=kb)
        except Exception:
            await target.message.answer(text, parse_mode="HTML", reply_markup=kb)


@router.message(lambda m: m.text == "🛒 Корзина")
async def cart_button(message: Message, session: AsyncSession) -> None:
    await show_cart(message, session)


@router.callback_query(F.data == "open_cart")
async def cb_open_cart(call: CallbackQuery, session: AsyncSession) -> None:
    await call.answer()
    await show_cart(call, session)


@router.callback_query(F.data.startswith("cart_inc:"))
async def cb_cart_inc(call: CallbackQuery, session: AsyncSession) -> None:
    try:
        item_id = int(call.data.split(":")[1])
    except (ValueError, IndexError):
        await call.answer("Ошибка.", show_alert=True)
        return

    repo = CartRepo(session)
    await repo.increment_item(item_id)
    await call.answer("➕ Добавлено")
    await show_cart(call, session)


@router.callback_query(F.data.startswith("cart_dec:"))
async def cb_cart_dec(call: CallbackQuery, session: AsyncSession) -> None:
    try:
        item_id = int(call.data.split(":")[1])
    except (ValueError, IndexError):
        await call.answer("Ошибка.", show_alert=True)
        return

    repo = CartRepo(session)
    await repo.decrement_item(item_id)
    await call.answer("➖ Убрано")
    await show_cart(call, session)


@router.callback_query(F.data.startswith("cart_del:"))
async def cb_cart_del(call: CallbackQuery, session: AsyncSession) -> None:
    try:
        item_id = int(call.data.split(":")[1])
    except (ValueError, IndexError):
        await call.answer("Ошибка.", show_alert=True)
        return

    repo = CartRepo(session)
    await repo.remove_item(item_id)
    await call.answer("🗑️ Удалено")
    await show_cart(call, session)


@router.callback_query(F.data == "cart_clear_confirm")
async def cb_cart_clear_confirm(call: CallbackQuery) -> None:
    await call.answer()
    await call.message.edit_text(
        "❓ Вы уверены, что хотите очистить корзину?",
        reply_markup=cart_clear_confirm_keyboard(),
    )


@router.callback_query(F.data == "cart_clear_yes")
async def cb_cart_clear_yes(call: CallbackQuery, session: AsyncSession) -> None:
    await call.answer("🗑️ Корзина очищена")
    repo = CartRepo(session)
    await repo.clear_cart(call.from_user.id)
    await show_cart(call, session)
