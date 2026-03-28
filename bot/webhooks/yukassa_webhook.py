import ipaddress
from typing import List

import structlog
from aiohttp import web
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.models import OrderStatus, PaymentStatus
from bot.database.repo.order import OrderRepo
from bot.database.repo.user_repo import UserRepo
from bot.database.session import async_session_factory

logger = structlog.get_logger()

# YooKassa official IP ranges
YUKASSA_IPS: List[ipaddress.IPv4Network] = [
    ipaddress.IPv4Network("185.71.76.0/27"),
    ipaddress.IPv4Network("185.71.77.0/27"),
    ipaddress.IPv4Network("77.75.153.0/25"),
    ipaddress.IPv4Network("77.75.156.11/32"),
    ipaddress.IPv4Network("77.75.156.35/32"),
    ipaddress.IPv4Network("77.75.154.128/25"),
    ipaddress.IPv4Network("2a02:5180::/32"),
]


def is_yukassa_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.IPv4Address(ip_str)
        return any(ip in net for net in YUKASSA_IPS if isinstance(net, ipaddress.IPv4Network))
    except (ValueError, TypeError):
        try:
            ip6 = ipaddress.IPv6Address(ip_str)
            for net in YUKASSA_IPS:
                if isinstance(net, ipaddress.IPv6Network):
                    if ip6 in net:
                        return True
        except ValueError:
            pass
        return False


async def yukassa_webhook_handler(request: web.Request) -> web.Response:
    # IP verification
    forwarded_for = request.headers.get("X-Forwarded-For")
    client_ip = forwarded_for.split(",")[0].strip() if forwarded_for else request.remote

    if not is_yukassa_ip(client_ip):
        logger.warning("yukassa_webhook_invalid_ip", ip=client_ip)
        return web.Response(status=403, text="Forbidden")

    try:
        body = await request.json()
    except Exception as e:
        logger.error("yukassa_webhook_parse_error", error=str(e))
        return web.Response(status=400, text="Bad Request")

    event_type = body.get("event")
    obj = body.get("object", {})
    payment_id = obj.get("id")
    metadata = obj.get("metadata", {})
    order_id_str = metadata.get("order_id")
    telegram_user_id_str = metadata.get("telegram_user_id")

    if not payment_id or not order_id_str:
        logger.warning("yukassa_webhook_missing_fields", body=body)
        return web.Response(status=200)

    try:
        order_id = int(order_id_str)
        telegram_user_id = int(telegram_user_id_str) if telegram_user_id_str else None
    except (ValueError, TypeError):
        logger.error("yukassa_webhook_invalid_ids", order_id=order_id_str)
        return web.Response(status=200)

    bot = request.app["bot"]

    async with async_session_factory() as session:
        try:
            order_repo = OrderRepo(session)
            user_repo = UserRepo(session)

            if event_type == "payment.succeeded":
                order = await order_repo.update_payment_status(
                    order_id=order_id,
                    payment_status=PaymentStatus.SUCCEEDED,
                    payment_id=payment_id,
                )
                if order:
                    await session.commit()
                    from bot.services.notification import (
                        notify_admin_new_order,
                        notify_user_order_paid,
                    )
                    await notify_admin_new_order(bot, order)
                    if telegram_user_id:
                        await notify_user_order_paid(bot, telegram_user_id, order)
                    logger.info("payment_succeeded", order_id=order_id, payment_id=payment_id)

            elif event_type == "payment.canceled":
                order = await order_repo.update_payment_status(
                    order_id=order_id,
                    payment_status=PaymentStatus.CANCELLED,
                    payment_id=payment_id,
                )
                if order:
                    await session.commit()
                    if telegram_user_id:
                        from bot.services.notification import notify_user_payment_failed
                        await notify_user_payment_failed(bot, telegram_user_id, order_id)
                    logger.info("payment_canceled", order_id=order_id)

            else:
                logger.info("yukassa_webhook_unknown_event", event=event_type)

        except Exception as e:
            await session.rollback()
            logger.error("yukassa_webhook_processing_error", error=str(e), order_id=order_id)
            return web.Response(status=500)

    return web.Response(status=200)
