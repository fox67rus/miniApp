"""aiogram 3 long polling bot: /start and Mini App menu button."""

from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardMarkup, MenuButtonWebApp, Message, WebAppInfo

from app.bot.keyboards import MENU_BUTTON_TEXT, START_BUTTON_TEXT, webapp_keyboard
from app.config import get_settings

logger = logging.getLogger(__name__)
router = Router()

START_TEXT = (
    "Здравствуйте! Здесь можно рассчитать ориентировочную стоимость и срок разработки, "
    "оформить заявку и отслеживать её статус."
)


def build_start_keyboard(webapp_url: str) -> InlineKeyboardMarkup:
    """Return the /start Web App keyboard."""
    return webapp_keyboard(webapp_url, START_BUTTON_TEXT)


def build_menu_button(webapp_url: str) -> MenuButtonWebApp:
    """Return the Mini App menu button used at startup and in /start."""
    return MenuButtonWebApp(
        text=MENU_BUTTON_TEXT,
        web_app=WebAppInfo(url=webapp_url),
    )


@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    """Send the welcome text and Mini App button."""
    settings = get_settings()
    markup = None
    if settings.webapp_url:
        markup = build_start_keyboard(settings.webapp_url)
    await message.answer(START_TEXT, reply_markup=markup)
    if message.bot is not None:
        await configure_menu_button(message.bot, chat_id=message.chat.id)


async def configure_menu_button(bot: Bot, chat_id: int | None = None) -> None:
    """Set the chat menu button when WEBAPP_URL is configured."""
    settings = get_settings()
    if not settings.webapp_url:
        logger.info("WEBAPP_URL is empty; skip setChatMenuButton")
        return
    try:
        kwargs: dict[str, object] = {"menu_button": build_menu_button(settings.webapp_url)}
        if chat_id is not None:
            kwargs["chat_id"] = chat_id
        await bot.set_chat_menu_button(**kwargs)
    except Exception:
        logger.exception("Failed to set chat menu button")


async def run_bot() -> None:
    """Start long polling. API process must not call this."""
    settings = get_settings()
    logging.basicConfig(level=settings.log_level)
    if not settings.bot_token_configured():
        logger.warning("BOT_TOKEN is not configured; bot polling is idle")
        await asyncio.Event().wait()
        return

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    await configure_menu_button(bot)
    logger.info("Starting bot long polling")
    try:
        await dispatcher.start_polling(bot)
    finally:
        await bot.session.close()


def main() -> None:
    """CLI entry point for the bot container."""
    asyncio.run(run_bot())


if __name__ == "__main__":
    main()
