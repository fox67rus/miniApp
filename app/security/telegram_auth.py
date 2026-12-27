"""Validate Telegram Mini App initData and resolve server-side roles."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Annotated, Any
from urllib.parse import parse_qsl

from fastapi import Depends, Header, HTTPException, status

from app.config import Settings, get_settings

INIT_DATA_HEADER = "X-Telegram-Init-Data"
CLOCK_SKEW_SECONDS = 60


@dataclass(frozen=True)
class TelegramUser:
    """Trusted Telegram profile extracted from validated initData."""

    telegram_id: int
    username: str | None
    first_name: str
    last_name: str | None
    role: str


def _unauthorized() -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid initData")


def build_data_check_string(pairs: list[tuple[str, str]]) -> str:
    """Build the Telegram data_check_string from query pairs."""
    filtered = [(key, value) for key, value in pairs if key != "hash"]
    filtered.sort(key=lambda item: item[0])
    return "\n".join(f"{key}={value}" for key, value in filtered)


def sign_init_data(fields: dict[str, str], bot_token: str) -> str:
    """Return hex HMAC for tests and local signing helpers."""
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    payload = "\n".join(f"{key}={fields[key]}" for key in sorted(fields))
    return hmac.new(secret_key, payload.encode(), hashlib.sha256).hexdigest()


def validate_init_data(
    init_data: str,
    bot_token: str,
    max_age_seconds: int,
    now: int | None = None,
) -> dict[str, Any]:
    """Validate raw initData and return parsed fields, including user JSON."""
    if not init_data or not bot_token:
        raise _unauthorized()

    pairs = parse_qsl(init_data, keep_blank_values=True)
    values = dict(pairs)
    received_hash = values.get("hash")
    if not received_hash:
        raise _unauthorized()

    data_check_string = build_data_check_string(pairs)
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    expected_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_hash, received_hash):
        raise _unauthorized()

    raw_auth_date = values.get("auth_date")
    if raw_auth_date is None:
        raise _unauthorized()
    try:
        auth_date = int(raw_auth_date)
    except ValueError as exc:
        raise _unauthorized() from exc

    current = int(time.time() if now is None else now)
    if current - auth_date > max_age_seconds or auth_date > current + CLOCK_SKEW_SECONDS:
        raise _unauthorized()

    raw_user = values.get("user")
    if not raw_user:
        raise _unauthorized()
    try:
        user = json.loads(raw_user)
    except json.JSONDecodeError as exc:
        raise _unauthorized() from exc
    if not isinstance(user, dict) or "id" not in user:
        raise _unauthorized()
    return {"fields": values, "user": user, "auth_date": auth_date}


def resolve_role(telegram_id: int, settings: Settings) -> str:
    """Return admin if telegram_id is listed in ADMIN_TELEGRAM_IDS."""
    if telegram_id in settings.parsed_admin_telegram_ids():
        return "admin"
    return "client"


def parse_telegram_user(user: dict[str, Any], settings: Settings) -> TelegramUser:
    """Build a trusted TelegramUser from validated initData user JSON."""
    try:
        telegram_id = int(user["id"])
    except (KeyError, TypeError, ValueError) as exc:
        raise _unauthorized() from exc
    first_name = str(user.get("first_name") or "")
    username = user.get("username")
    last_name = user.get("last_name")
    return TelegramUser(
        telegram_id=telegram_id,
        username=str(username) if username else None,
        first_name=first_name,
        last_name=str(last_name) if last_name else None,
        role=resolve_role(telegram_id, settings),
    )


async def require_user(
    x_telegram_init_data: Annotated[str | None, Header(alias=INIT_DATA_HEADER)] = None,
    settings: Settings = Depends(get_settings),
) -> TelegramUser:
    """Validate X-Telegram-Init-Data and return the trusted user."""
    if not x_telegram_init_data:
        raise _unauthorized()
    parsed = validate_init_data(
        x_telegram_init_data,
        settings.bot_token,
        settings.init_data_max_age_seconds,
    )
    return parse_telegram_user(parsed["user"], settings)


async def require_admin(
    user: TelegramUser = Depends(require_user),
) -> TelegramUser:
    """Allow only users whose telegram_id is in ADMIN_TELEGRAM_IDS."""
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")
    return user
