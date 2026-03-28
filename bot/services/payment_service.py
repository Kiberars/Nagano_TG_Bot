import uuid
from decimal import Decimal
from typing import Optional

import structlog
from yookassa import Configuration, Payment
from yookassa.domain.models import Currency
from yookassa.domain.request import PaymentRequest, PaymentRequestBuilder

from bot.config import settings

logger = structlog.get_logger()

Configuration.account_id = settings.yukassa_shop_id
Configuration.secret_key = settings.yukassa_secret_key


async def create_payment_link(
    order_id: int,
    amount: Decimal,
    telegram_user_id: int,
    description: str = "",
) -> Optional[str]:
    try:
        idempotence_key = str(uuid.uuid4())
        builder = PaymentRequestBuilder()
        builder.set_amount({"value": str(amount), "currency": Currency.RUB})
        builder.set_confirmation(
            {
                "type": "redirect",
                "return_url": settings.yukassa_return_url,
            }
        )
        builder.set_capture(True)
        builder.set_description(description or f"Заказ #{order_id} — НАГАНО")
        builder.set_metadata(
            {
                "order_id": str(order_id),
                "telegram_user_id": str(telegram_user_id),
            }
        )

        request = builder.build()
        payment = Payment.create(request, idempotence_key)
        return payment.confirmation.confirmation_url, payment.id
    except Exception as e:
        logger.error("payment_creation_failed", order_id=order_id, error=str(e))
        return None, None


def get_payment_provider_data(order_id: int, telegram_user_id: int) -> dict:
    """Returns provider_data for Telegram Payments (invoice method)."""
    return {
        "receipt": {
            "items": [
                {
                    "description": f"Заказ #{order_id} — НАГАНО",
                    "quantity": "1.00",
                    "amount": {"value": "0.00", "currency": "RUB"},
                    "vat_code": 1,
                }
            ]
        }
    }


async def check_payment_status(payment_id: str) -> Optional[str]:
    try:
        payment = Payment.find_one(payment_id)
        return payment.status
    except Exception as e:
        logger.error("payment_status_check_failed", payment_id=payment_id, error=str(e))
        return None
