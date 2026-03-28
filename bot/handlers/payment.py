import json

import structlog
from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
)
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import PaymentMethod, settings
from bot.database.repo.cart import CartRepo
from bot.database.repo.order import OrderRepo
from bot.handlers.checkout import CheckoutStates
from bot.keyboards.checkout_kb import main_menu_keyboard, payment_link_keyboard
from bot.services.notification import notify_admin_new_order, notify_user_order_paid
from bot.services.payment_service import create_payment_link

logger = structlog.get_logger()
router = Router()


@router.callback_query(F.data == "pay_order")
async def cb_pay_order(
    call: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
    bot: Bot,
) -> None:
    await call.answer()
    data = await state.get_data()

    required = ("customer_name", "customer_phone", "delivery_address")
    if not all(k in data for k in required):
        await call.message.answer("Ошибка: данные заказа утеряны. Начните оформление заново.")
        await state.clear()
        return

    try:
        order_repo = OrderRepo(session)
        order = await order_repo.create_order_from_cart(
            telegram_id=call.from_user.id,
            delivery_address=data["delivery_address"],
            customer_name=data["customer_name"],
            customer_phone=data["customer_phone"],
            comment=data.get("comment"),
        )

        cart_repo = CartRepo(session)
        await cart_repo.clear_cart(call.from_user.id)
        await state.clear()

        if settings.payment_method == PaymentMethod.link:
            await _send_payment_link(call, session, order, bot)
        else:
            await _send_invoice(call, order, bot)

    except ValueError as e:
        logger.warning("order_creation_failed", error=str(e), user_id=call.from_user.id)
        await call.message.answer(f"❌ Ошибка: {e}")
    except Exception as e:
        logger.error("pay_order_error", error=str(e), user_id=call.from_user.id)
        await call.message.answer("❌ Произошла ошибка при создании заказа. Попробуйте позже.")


async def _send_payment_link(call: CallbackQuery, session: AsyncSession, order, bot: Bot) -> None:
    payment_url, payment_id = await create_payment_link(
        order_id=order.id,
        amount=order.total_amount,
        telegram_user_id=call.from_user.id,
        description=f"Заказ #{order.id} — НАГАНО",
    )

    if not payment_url:
        await call.message.answer(
            "❌ Не удалось создать ссылку на оплату. Свяжитесь с нами: +7 950 54-56-560"
        )
        return

    order_repo = OrderRepo(session)
    await order_repo.set_payment_id(order.id, payment_id)

    await call.message.answer(
        f"🧾 <b>Заказ #{order.id} создан!</b>\n\n"
        f"💰 Сумма к оплате: <b>{int(order.total_amount)} ₽</b>\n\n"
        f"Нажмите кнопку ниже для оплаты:",
        parse_mode="HTML",
        reply_markup=payment_link_keyboard(payment_url),
    )


async def _send_invoice(call: CallbackQuery, order, bot: Bot) -> None:
    prices = [LabeledPrice(label=f"Заказ #{order.id}", amount=int(order.total_amount) * 100)]
    await bot.send_invoice(
        chat_id=call.from_user.id,
        title=f"Заказ #{order.id} — НАГАНО",
        description=f"Доставка по адресу: {order.delivery_address}",
        payload=json.dumps({"order_id": order.id, "telegram_user_id": call.from_user.id}),
        provider_token=settings.yukassa_secret_key,
        currency="RUB",
        prices=prices,
        start_parameter=f"order_{order.id}",
        need_name=False,
        need_phone_number=False,
        need_email=False,
        need_shipping_address=False,
    )


@router.pre_checkout_query()
async def pre_checkout(pre_checkout_query: PreCheckoutQuery) -> None:
    await pre_checkout_query.answer(ok=True)


@router.message(F.successful_payment)
async def successful_payment(message: Message, session: AsyncSession, bot: Bot) -> None:
    try:
        payload = json.loads(message.successful_payment.invoice_payload)
        order_id = int(payload["order_id"])

        order_repo = OrderRepo(session)
        from bot.database.models import OrderStatus, PaymentStatus
        order = await order_repo.update_payment_status(
            order_id=order_id,
            payment_status=PaymentStatus.SUCCEEDED,
            payment_id=message.successful_payment.provider_payment_charge_id,
        )

        if order:
            await notify_admin_new_order(bot, order)
            await notify_user_order_paid(bot, message.from_user.id, order)
        else:
            logger.error("order_not_found_after_payment", order_id=order_id)
    except Exception as e:
        logger.error("successful_payment_handler_error", error=str(e))
        await message.answer("✅ Оплата получена! Мы уже готовим ваш заказ.")
