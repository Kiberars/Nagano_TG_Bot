from datetime import timezone, timedelta
from typing import Optional

import structlog
from aiogram import Bot

from bot.config import settings
from bot.database.models import Order, OrderStatus
from bot.keyboards.checkout_kb import admin_order_keyboard

logger = structlog.get_logger()

MSK_OFFSET = timedelta(hours=5)  # UTC+5 for Kamensk-Uralsky


def format_order_for_admin(order: Order) -> str:
    status_map = {
        OrderStatus.NEW: "🆕 НОВЫЙ",
        OrderStatus.PAID: "✅ ОПЛАЧЕН",
        OrderStatus.IN_PROGRESS: "🔄 В РАБОТЕ",
        OrderStatus.DELIVERED: "✔️ ДОСТАВЛЕН",
        OrderStatus.CANCELLED: "❌ ОТМЕНЁН",
    }
    status_label = status_map.get(order.status, order.status.value)

    local_time = order.created_at.replace(tzinfo=timezone.utc) + MSK_OFFSET

    lines = [
        f"🆕 ЗАКАЗ #{order.id} — {status_label}\n",
        f"👤 Клиент: {order.customer_name or 'Не указано'}",
        f"📱 Телефон: {order.customer_phone or 'Не указано'}",
        f"📍 Адрес: {order.delivery_address}",
    ]

    if order.comment:
        lines.append(f"💬 Комментарий: {order.comment}")

    lines.append("\n🛒 Состав заказа:")
    for item in order.items:
        subtotal = item.price_snapshot * item.quantity
        lines.append(f"• {item.product_name_snapshot} × {item.quantity} — {int(subtotal)} ₽")

    lines.append(f"\n💰 Итого: {int(order.total_amount)} ₽")
    lines.append(f"💳 Оплата: {order.payment_status.value}")

    if order.payment_id:
        lines.append(f"🆔 Payment ID: {order.payment_id}")

    lines.append(f"⏰ Время заказа: {local_time.strftime('%H:%M')} (UTC+5)")

    return "\n".join(lines)


async def notify_admin_new_order(bot: Bot, order: Order) -> None:
    try:
        text = format_order_for_admin(order)
        kb = admin_order_keyboard(order.id)
        await bot.send_message(
            chat_id=settings.admin_chat_id,
            text=text,
            reply_markup=kb,
        )
        logger.info("admin_notified", order_id=order.id)
    except Exception as e:
        logger.error("admin_notification_failed", order_id=order.id, error=str(e))


async def notify_user_order_paid(bot: Bot, telegram_id: int, order: Order) -> None:
    try:
        text = (
            f"✅ <b>Ваш заказ #{order.id} оплачен!</b>\n\n"
            f"💰 Сумма: {int(order.total_amount)} ₽\n"
            f"📍 Адрес: {order.delivery_address}\n\n"
            f"Мы уже готовим ваш заказ. Ожидайте доставку!"
        )
        await bot.send_message(chat_id=telegram_id, text=text, parse_mode="HTML")
        logger.info("user_notified_paid", order_id=order.id, telegram_id=telegram_id)
    except Exception as e:
        logger.error("user_notification_failed", order_id=order.id, error=str(e))


async def notify_user_payment_failed(bot: Bot, telegram_id: int, order_id: int) -> None:
    try:
        text = (
            f"❌ <b>Оплата заказа #{order_id} не прошла.</b>\n\n"
            f"Попробуйте оформить заказ снова или свяжитесь с нами:\n"
            f"📞 +7 950 54-56-560"
        )
        await bot.send_message(chat_id=telegram_id, text=text, parse_mode="HTML")
    except Exception as e:
        logger.error("user_payment_failed_notification_error", order_id=order_id, error=str(e))


async def notify_user_status_update(bot: Bot, telegram_id: int, order: Order) -> None:
    status_messages = {
        OrderStatus.IN_PROGRESS: "🔄 Ваш заказ принят в работу и готовится!",
        OrderStatus.DELIVERED: "🚴 Ваш заказ передан курьеру! Ожидайте.",
        OrderStatus.CANCELLED: "❌ Ваш заказ отменён. По вопросам: +7 950 54-56-560",
    }
    msg = status_messages.get(order.status)
    if msg:
        try:
            await bot.send_message(
                chat_id=telegram_id,
                text=f"{msg}\n\n📦 Заказ #{order.id} на сумму {int(order.total_amount)} ₽",
            )
        except Exception as e:
            logger.error("status_update_notification_failed", order_id=order.id, error=str(e))
