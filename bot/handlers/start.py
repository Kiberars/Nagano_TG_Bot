import structlog
from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.repo.cart import CartRepo
from bot.keyboards.checkout_kb import main_menu_keyboard

logger = structlog.get_logger()
router = Router()

LOGO_URL = "https://nagano66.ru/img/logo.png"

WELCOME_TEXT = (
    "👋 Добро пожаловать в <b>НАГАНО</b> — доставку суши и роллов!\n\n"
    "🕐 Время работы: 10:00–23:00\n"
    "📞 Телефон: +7 950 54-56-560\n"
    "🌐 Сайт: nagano66.ru\n\n"
    "Выберите раздел в меню ниже 👇"
)


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession) -> None:
    try:
        repo = CartRepo(session)
        await repo.get_or_create_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )
        try:
            await message.answer_photo(
                photo=LOGO_URL,
                caption=WELCOME_TEXT,
                parse_mode="HTML",
                reply_markup=main_menu_keyboard(),
            )
        except Exception:
            await message.answer(
                WELCOME_TEXT,
                parse_mode="HTML",
                reply_markup=main_menu_keyboard(),
            )
    except Exception as e:
        logger.error("start_handler_error", error=str(e), user_id=message.from_user.id)
        await message.answer("Произошла ошибка. Попробуйте позже.")


@router.message(lambda m: m.text == "📞 Контакты")
async def contacts(message: Message) -> None:
    text = (
        "📞 <b>Контакты НАГАНО</b>\n\n"
        "📱 Телефон: +7 950 54-56-560\n"
        "🕐 Время работы: 10:00–23:00\n"
        "📍 Каменск-Уральский\n"
        "🌐 nagano66.ru"
    )
    await message.answer(text, parse_mode="HTML")
