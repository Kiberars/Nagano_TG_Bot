import asyncio
import logging
import sys

import structlog
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

from bot.config import FsmStorage, settings
from bot.database.models import Base
from bot.database.session import engine
from bot.handlers import admin, cart, catalog, checkout, payment, start
from bot.middlewares.db import DBSessionMiddleware
from bot.middlewares.throttling import ThrottlingMiddleware
from bot.webhooks.yukassa_webhook import yukassa_webhook_handler

structlog.configure(
    wrapper_class=structlog.make_filtering_bound_logger(
        getattr(logging, settings.log_level.upper(), logging.INFO)
    )
)
logger = structlog.get_logger()


async def on_startup(bot: Bot) -> None:
    logger.info("setting_webhook", url=settings.webhook_url)
    await bot.set_webhook(
        url=settings.webhook_url,
        allowed_updates=["message", "callback_query", "pre_checkout_query", "successful_payment"],
        drop_pending_updates=True,
    )
    logger.info("webhook_set")


async def on_shutdown(bot: Bot) -> None:
    logger.info("deleting_webhook")
    await bot.delete_webhook()
    await engine.dispose()
    logger.info("shutdown_complete")


def create_bot() -> Bot:
    return Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher(bot: Bot) -> Dispatcher:
    if settings.fsm_storage == FsmStorage.redis:
        from aiogram.fsm.storage.redis import RedisStorage
        storage = RedisStorage.from_url(settings.redis_url)
        logger.info("using_redis_storage")
    else:
        storage = MemoryStorage()
        logger.info("using_memory_storage")

    dp = Dispatcher(storage=storage)

    # Middlewares
    dp.message.middleware(DBSessionMiddleware())
    dp.callback_query.middleware(DBSessionMiddleware())
    dp.message.middleware(ThrottlingMiddleware())

    # Routers
    dp.include_router(start.router)
    dp.include_router(catalog.router)
    dp.include_router(cart.router)
    dp.include_router(checkout.router)
    dp.include_router(payment.router)
    dp.include_router(admin.router)

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    return dp


def create_app() -> web.Application:
    bot = create_bot()
    dp = create_dispatcher(bot)

    app = web.Application()
    app["bot"] = bot

    # YooKassa webhook route
    app.router.add_post("/yukassa/webhook", yukassa_webhook_handler)

    # Telegram webhook
    webhook_requests_handler = SimpleRequestHandler(dispatcher=dp, bot=bot)
    webhook_requests_handler.register(app, path=settings.webhook_path)
    setup_application(app, dp, bot=bot)

    return app


def main() -> None:
    app = create_app()
    web.run_app(app, host=settings.app_host, port=settings.app_port)


if __name__ == "__main__":
    main()
