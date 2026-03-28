import time
from typing import Any, Awaitable, Callable, Dict

import structlog
from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

logger = structlog.get_logger()

THROTTLE_TIME = 1.0  # seconds


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self, throttle_time: float = THROTTLE_TIME):
        self.throttle_time = throttle_time
        self._cache: Dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None:
            return await handler(event, data)

        user_id = user.id
        now = time.monotonic()
        last_call = self._cache.get(user_id, 0.0)

        if now - last_call < self.throttle_time:
            logger.debug("throttled", user_id=user_id)
            if isinstance(event, Message):
                await event.answer("⏳ Не так быстро! Подождите секунду.")
            return None

        self._cache[user_id] = now
        return await handler(event, data)
