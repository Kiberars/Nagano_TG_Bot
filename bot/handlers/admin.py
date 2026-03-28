import structlog
from aiogram import Bot, F, Router
from aiogram.filters import Filter
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from bot.database.models import OrderStatus
from bot.database.repo.order import OrderRepo
from bot.keyboards.checkout_kb import admin_order_keyboard
from bot.services.notification import notify_user_status_update

logger = structlog.get_logger()
router = Router()


class IsAdmin(Filter):
    async def __call__(self, call: CallbackQuery) -> bool:
        return call.from_user.id == settings.admin_chat_id


@router.callback_query(IsAdmin(), F.data.startswith("admin_status:"))
async def cb_admin_status(call: CallbackQuery, session: AsyncSession, bot: Bot) -> None:
    try:
        _, order_id_str, new_status_str = call.data.split(":")
        order_id = int(order_id_str)
        new_status = OrderStatus(new_status_str)
    except (ValueError, KeyError):
        await call.answer("Неверный формат команды.", show_alert=True)
        return

    order_repo = OrderRepo(session)
    order = await order_repo.update_status(order_id, new_status)

    if not order:
        await call.answer("Заказ не найден.", show_alert=True)
        return

    status_labels = {
        OrderStatus.IN_PROGRESS: "✅ Принят в работу",
        OrderStatus.DELIVERED: "🚴 Передан курьеру / Доставлен",
        OrderStatus.CANCELLED: "❌ Отменён",
    }
    label = status_labels.get(new_status, new_status.value)

    await call.answer(f"Статус обновлён: {label}")

    try:
        await call.message.edit_reply_markup(reply_markup=admin_order_keyboard(order_id))
    except Exception:
        pass

    # Notify user
    if order.user:
        await notify_user_status_update(bot, order.user.telegram_id, order)
    else:
        logger.warning("no_user_for_order", order_id=order_id)
