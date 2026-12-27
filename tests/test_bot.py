"""Bot /start handler and keyboard tests without live Telegram."""

from unittest.mock import AsyncMock

import pytest
from app.bot.keyboards import MENU_BUTTON_TEXT, START_BUTTON_TEXT
from app.bot.main import (
    START_TEXT,
    build_menu_button,
    build_start_keyboard,
    configure_menu_button,
    handle_start,
)
from app.config import get_settings


def test_start_keyboard_uses_webapp_url() -> None:
    markup = build_start_keyboard("https://example.test/miniapp")
    button = markup.inline_keyboard[0][0]
    assert button.text == START_BUTTON_TEXT
    assert button.web_app is not None
    assert button.web_app.url == "https://example.test/miniapp"


def test_menu_button_uses_configured_text_and_url() -> None:
    button = build_menu_button("https://example.test/miniapp")
    assert button.text == MENU_BUTTON_TEXT
    assert button.web_app.url == "https://example.test/miniapp"


def _start_message(chat_id: int = 4242) -> AsyncMock:
    message = AsyncMock()
    message.chat.id = chat_id
    message.bot = AsyncMock()
    return message


@pytest.mark.asyncio
async def test_start_handler_sends_welcome_and_webapp_button() -> None:
    get_settings.cache_clear()
    message = _start_message()
    await handle_start(message)
    message.answer.assert_awaited_once()
    args, kwargs = message.answer.await_args
    assert args[0] == START_TEXT
    markup = kwargs["reply_markup"]
    button = markup.inline_keyboard[0][0]
    assert button.text == START_BUTTON_TEXT
    assert button.web_app.url == get_settings().webapp_url


@pytest.mark.asyncio
async def test_start_handler_sets_menu_button_for_chat() -> None:
    get_settings.cache_clear()
    message = _start_message(chat_id=777)
    await handle_start(message)
    message.bot.set_chat_menu_button.assert_awaited_once()
    kwargs = message.bot.set_chat_menu_button.await_args.kwargs
    assert kwargs["chat_id"] == 777
    menu_button = kwargs["menu_button"]
    assert menu_button.text == MENU_BUTTON_TEXT
    assert menu_button.web_app.url == get_settings().webapp_url


@pytest.mark.asyncio
async def test_start_handler_menu_button_error_does_not_block_welcome() -> None:
    get_settings.cache_clear()
    message = _start_message()
    message.bot.set_chat_menu_button.side_effect = RuntimeError("telegram down")
    await handle_start(message)
    message.answer.assert_awaited_once()
    args, kwargs = message.answer.await_args
    assert args[0] == START_TEXT
    assert kwargs["reply_markup"] is not None
    message.bot.set_chat_menu_button.assert_awaited_once()


@pytest.mark.asyncio
async def test_menu_button_error_does_not_raise() -> None:
    bot = AsyncMock()
    bot.set_chat_menu_button.side_effect = RuntimeError("telegram down")
    await configure_menu_button(bot)
    bot.set_chat_menu_button.assert_awaited_once()
    assert "chat_id" not in bot.set_chat_menu_button.await_args.kwargs


@pytest.mark.asyncio
async def test_startup_menu_button_stays_global() -> None:
    get_settings.cache_clear()
    bot = AsyncMock()
    await configure_menu_button(bot)
    bot.set_chat_menu_button.assert_awaited_once()
    kwargs = bot.set_chat_menu_button.await_args.kwargs
    assert "chat_id" not in kwargs
    assert kwargs["menu_button"].text == MENU_BUTTON_TEXT
    assert kwargs["menu_button"].web_app.url == get_settings().webapp_url
