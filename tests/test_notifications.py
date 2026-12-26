"""Notification tests with mocked Bot API sends."""

from unittest.mock import AsyncMock

import pytest
from app.bot.keyboards import ADMIN_OPEN_BUTTON_TEXT
from app.config import get_settings
from app.db.models import Request
from app.db.seed import seed_catalog
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tests.init_data import ADMIN_ID, CLIENT_ID, auth_header

REQUEST_BODY = {
    "service_slug": "telegram-mini-app",
    "option_slugs": ["db-and-admin", "urgent-start"],
    "description": "Need a catalog Mini App with admin inbox.",
    "extra_contact": "<script>alert(1)</script>",
}


@pytest.mark.asyncio
async def test_create_request_notifies_client_and_admin(
    api_client: AsyncClient,
    db_session: AsyncSession,
    mock_telegram_send: AsyncMock,
) -> None:
    await seed_catalog(db_session)
    response = await api_client.post(
        "/api/requests",
        json=REQUEST_BODY,
        headers=auth_header(CLIENT_ID),
    )
    assert response.status_code == 201
    request_id = response.json()["id"]

    assert mock_telegram_send.await_count == 2
    client_call = mock_telegram_send.await_args_list[0]
    admin_call = mock_telegram_send.await_args_list[1]

    assert client_call.args[0] == CLIENT_ID
    assert f"#{request_id}" in client_call.args[1]
    assert "от 32500 ₽" in client_call.args[1]
    assert "предварительный" in client_call.args[1]

    assert admin_call.args[0] == ADMIN_ID
    assert f"#{request_id}" in admin_call.args[1]
    assert "от 32500 ₽" in admin_call.args[1]
    assert "&lt;script&gt;" in admin_call.args[1]
    markup = admin_call.kwargs["reply_markup"]
    button = markup.inline_keyboard[0][0]
    assert button.text == ADMIN_OPEN_BUTTON_TEXT
    assert button.web_app is not None
    assert button.web_app.url == "https://example.test/miniapp"


@pytest.mark.asyncio
async def test_status_update_notifies_client(
    api_client: AsyncClient,
    db_session: AsyncSession,
    mock_telegram_send: AsyncMock,
) -> None:
    await seed_catalog(db_session)
    created = await api_client.post(
        "/api/requests",
        json=REQUEST_BODY,
        headers=auth_header(CLIENT_ID),
    )
    request_id = created.json()["id"]
    mock_telegram_send.reset_mock()

    patched = await api_client.patch(
        f"/api/admin/requests/{request_id}/status",
        json={"status": "estimating", "admin_comment": "Уточню <b>детали</b>"},
        headers=auth_header(ADMIN_ID, username="admin"),
    )
    assert patched.status_code == 200
    mock_telegram_send.assert_awaited_once()
    call = mock_telegram_send.await_args
    assert call.args[0] == CLIENT_ID
    assert f"#{request_id}" in call.args[1]
    assert "На оценке" in call.args[1]
    assert "Уточню &lt;b&gt;детали&lt;/b&gt;" in call.args[1]


@pytest.mark.asyncio
async def test_notify_failure_does_not_rollback_create_or_status(
    api_client: AsyncClient,
    db_session: AsyncSession,
    mock_telegram_send: AsyncMock,
) -> None:
    await seed_catalog(db_session)
    mock_telegram_send.side_effect = RuntimeError("telegram down")

    created = await api_client.post(
        "/api/requests",
        json=REQUEST_BODY,
        headers=auth_header(CLIENT_ID),
    )
    assert created.status_code == 201
    request_id = created.json()["id"]

    stored = await db_session.scalar(select(Request).where(Request.id == request_id))
    assert stored is not None

    patched = await api_client.patch(
        f"/api/admin/requests/{request_id}/status",
        json={"status": "in_progress"},
        headers=auth_header(ADMIN_ID, username="admin"),
    )
    assert patched.status_code == 200
    await db_session.refresh(stored)
    assert stored.status == "in_progress"


@pytest.mark.asyncio
async def test_admin_send_failure_still_notifies_other_admins(
    api_client: AsyncClient,
    db_session: AsyncSession,
    mock_telegram_send: AsyncMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "1001,1002")
    get_settings.cache_clear()
    await seed_catalog(db_session)

    async def _send(chat_id: int, text: str, **kwargs) -> None:
        if chat_id == 1001:
            raise RuntimeError("admin 1001 failed")

    mock_telegram_send.side_effect = _send
    response = await api_client.post(
        "/api/requests",
        json=REQUEST_BODY,
        headers=auth_header(CLIENT_ID),
    )
    assert response.status_code == 201
    recipients = [call.args[0] for call in mock_telegram_send.await_args_list]
    assert CLIENT_ID in recipients
    assert 1001 in recipients
    assert 1002 in recipients
    get_settings.cache_clear()
