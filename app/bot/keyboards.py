"""Inline keyboards for the Mini App bot."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

START_BUTTON_TEXT = "Рассчитать проект и оставить заявку"
ADMIN_OPEN_BUTTON_TEXT = "Открыть заявку в Mini App"
MENU_BUTTON_TEXT = "Рассчитать проект"


def webapp_keyboard(url: str, button_text: str) -> InlineKeyboardMarkup:
    """Build a single Web App inline button."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=button_text, web_app=WebAppInfo(url=url))],
        ]
    )
