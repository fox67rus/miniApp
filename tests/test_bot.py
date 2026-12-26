"""Bot /start handler and keyboard tests without live Telegram."""

from unittest.mock import AsyncMock

import pytest
from app.bot.keyboards import START_BUTTON_TEXT
from app.bot.main import START_TEXT, build_start_keyboard, configure_menu_button, handle_start
from app.config import get_settings


def test_start_keyboard_uses_webapp_url() -> None:
    markup = build_start_keyboard("https://example.test/miniapp")
    button = markup.inline_keyboard[0][0]
    assert button.text == START_BUTTON_TEXT
    assert button.web_app is not None
    assert button.web_app.url == "https://example.test/miniapp"


@pytest.mark.asyncio
async def test_start_handler_sends_welcome_and_webapp_button() -> None:
    get_settings.cache_clear()
    message = AsyncMock()
    await handle_start(message)
    message.answer.assert_awaited_once()
    args, kwargs = message.answer.await_args
    assert args[0] == START_TEXT
    markup = kwargs["reply_markup"]
    button = markup.inline_keyboard[0][0]
    assert button.text == START_BUTTON_TEXT
    assert button.web_app.url == get_settings().webapp_url


@pytest.mark.asyncio
async def test_menu_button_error_does_not_raise() -> None:
    bot = AsyncMock()
    bot.set_chat_menu_button.side_effect = RuntimeError("telegram down")
    await configure_menu_button(bot)
