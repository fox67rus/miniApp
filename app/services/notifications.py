"""Send request notifications through aiogram Bot HTTP calls."""

from __future__ import annotations

import logging

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.bot.keyboards import ADMIN_OPEN_BUTTON_TEXT, webapp_keyboard
from app.config import get_settings
from app.db.models import Request, User
from app.services.text import escape_telegram_html

logger = logging.getLogger(__name__)

STATUS_LABELS = {
    "new": "Новая",
    "estimating": "На оценке",
    "in_progress": "В работе",
    "done": "Готово",
    "cancelled": "Отменена",
}


def _format_options(request: Request) -> str:
    titles = [item.get("title", item.get("slug", "")) for item in request.selected_options_snapshot]
    if not titles:
        return "нет"
    return ", ".join(escape_telegram_html(str(title)) for title in titles)


def build_client_created_text(request: Request) -> str:
    """Client confirmation after a request is created."""
    return (
        f"Заявка #{request.id} принята.\n"
        f"Тип проекта: {escape_telegram_html(request.service_title_snapshot)}\n"
        f"Опции: {_format_options(request)}\n"
        f"Стоимость: от {request.estimated_price_rub} ₽\n"
        f"Срок: от {request.estimated_days_min} до {request.estimated_days_max} раб. дней\n"
        "Расчёт предварительный. Точная стоимость и срок фиксируются после короткого брифа."
    )


def build_admin_created_text(request: Request, user: User) -> str:
    """Admin card for a new request."""
    contact_parts: list[str] = []
    if user.username:
        contact_parts.append(f"@{escape_telegram_html(user.username)}")
    contact_parts.append(f'<a href="tg://user?id={user.telegram_id}">профиль</a>')
    extra = escape_telegram_html(request.extra_contact)
    extra_line = f"\nДоп. контакт: {extra}" if extra else ""
    return (
        f"Новая заявка #{request.id}\n"
        f"Контакт: {', '.join(contact_parts)}{extra_line}\n"
        f"Тип проекта: {escape_telegram_html(request.service_title_snapshot)}\n"
        f"Опции: {_format_options(request)}\n"
        f"Стоимость: от {request.estimated_price_rub} ₽\n"
        f"Срок: от {request.estimated_days_min} до {request.estimated_days_max} раб. дней\n"
        f"Описание: {escape_telegram_html(request.description)}"
    )


def build_client_status_text(request: Request) -> str:
    """Client notice after an admin status change."""
    label = STATUS_LABELS.get(request.status, request.status)
    text = f"Заявка #{request.id}: новый статус «{escape_telegram_html(label)}»."
    if request.admin_comment:
        text += f"\nКомментарий: {escape_telegram_html(request.admin_comment)}"
    return text


async def send_telegram_message(
    chat_id: int,
    text: str,
    *,
    with_webapp_button: bool = False,
) -> None:
    """Send one HTML message via Bot API. Does not poll."""
    settings = get_settings()
    if not settings.bot_token_configured():
        logger.warning("BOT_TOKEN is not configured; skip Telegram send to %s", chat_id)
        return

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    markup = None
    if with_webapp_button and settings.webapp_url:
        markup = webapp_keyboard(settings.webapp_url, ADMIN_OPEN_BUTTON_TEXT)
    try:
        await bot.send_message(chat_id=chat_id, text=text, reply_markup=markup)
    finally:
        await bot.session.close()


async def notify_request_created(request: Request, user: User) -> None:
    """Notify the client and every admin. Failures never raise to the caller."""
    settings = get_settings()
    try:
        await send_telegram_message(user.telegram_id, build_client_created_text(request))
    except Exception:
        logger.exception(
            "Failed to notify client %s about request %s",
            user.telegram_id,
            request.id,
        )

    admin_text = build_admin_created_text(request, user)
    for admin_id in settings.parsed_admin_telegram_ids():
        try:
            await send_telegram_message(admin_id, admin_text, with_webapp_button=True)
        except Exception:
            logger.exception(
                "Failed to notify admin %s about request %s",
                admin_id,
                request.id,
            )


async def notify_status_changed(request: Request, user: User) -> None:
    """Notify the client about a status update. Failures never raise."""
    try:
        await send_telegram_message(user.telegram_id, build_client_status_text(request))
    except Exception:
        logger.exception(
            "Failed to notify client %s about status of request %s",
            user.telegram_id,
            request.id,
        )
