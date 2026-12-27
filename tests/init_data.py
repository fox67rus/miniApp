"""Helpers to build signed Telegram initData for tests."""

from __future__ import annotations

import json
import time
from urllib.parse import urlencode

from app.security.telegram_auth import sign_init_data

TEST_BOT_TOKEN = "test-bot-token"
ADMIN_ID = 1001
CLIENT_ID = 2002
OTHER_CLIENT_ID = 3003


def make_init_data(
    telegram_id: int,
    *,
    first_name: str = "Ivan",
    username: str | None = "ivan_user",
    last_name: str | None = "Petrov",
    auth_date: int | None = None,
    bot_token: str = TEST_BOT_TOKEN,
    extra: dict[str, str] | None = None,
) -> str:
    """Return a signed initData query string."""
    user = {"id": telegram_id, "first_name": first_name}
    if username is not None:
        user["username"] = username
    if last_name is not None:
        user["last_name"] = last_name
    fields = {
        "auth_date": str(int(time.time() if auth_date is None else auth_date)),
        "user": json.dumps(user, separators=(",", ":")),
    }
    if extra:
        fields.update(extra)
    fields["hash"] = sign_init_data(fields, bot_token)
    return urlencode(fields)


def auth_header(telegram_id: int, **kwargs) -> dict[str, str]:
    """Return the X-Telegram-Init-Data header for a signed user."""
    return {"X-Telegram-Init-Data": make_init_data(telegram_id, **kwargs)}
