"""Request API isolation, pricing, and admin status tests."""

import pytest
from app.db.models import Request
from app.db.seed import seed_catalog
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from tests.init_data import ADMIN_ID, CLIENT_ID, OTHER_CLIENT_ID, auth_header

REQUEST_BODY = {
    "service_slug": "telegram-mini-app",
    "option_slugs": ["db-and-admin", "urgent-start"],
    "description": "Need a catalog Mini App with admin inbox.",
    "extra_contact": "hello@example.com",
}


async def _seed(session: AsyncSession) -> None:
    await seed_catalog(session)


@pytest.mark.asyncio
async def test_create_request_requires_valid_init_data(
    api_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed(db_session)
    missing = await api_client.post("/api/requests", json=REQUEST_BODY)
    assert missing.status_code == 401

    forged = await api_client.post(
        "/api/requests",
        json=REQUEST_BODY,
        headers={"X-Telegram-Init-Data": "user=hack&hash=00"},
    )
    assert forged.status_code == 401

    count = await db_session.scalar(select(func.count()).select_from(Request))
    assert count == 0


@pytest.mark.asyncio
async def test_create_request_uses_server_estimate(
    api_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed(db_session)
    payload = {
        **REQUEST_BODY,
        "estimated_price_rub": 1,
        "estimated_days_min": 1,
        "estimated_days_max": 1,
    }
    response = await api_client.post(
        "/api/requests",
        json=payload,
        headers=auth_header(CLIENT_ID),
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "new"
    assert body["estimated_price_rub"] == 32500
    assert body["estimated_days_min"] == 7
    assert body["estimated_days_max"] == 12
    assert body["service_title_snapshot"] == "Telegram Mini App"
    assert [item["slug"] for item in body["selected_options_snapshot"]] == [
        "db-and-admin",
        "urgent-start",
    ]


@pytest.mark.asyncio
async def test_client_cannot_access_admin_endpoints(
    api_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed(db_session)
    created = await api_client.post(
        "/api/requests",
        json=REQUEST_BODY,
        headers=auth_header(CLIENT_ID),
    )
    request_id = created.json()["id"]
    headers = auth_header(CLIENT_ID)

    list_response = await api_client.get("/api/admin/requests", headers=headers)
    detail_response = await api_client.get(f"/api/admin/requests/{request_id}", headers=headers)
    patch_response = await api_client.patch(
        f"/api/admin/requests/{request_id}/status",
        json={"status": "estimating"},
        headers=headers,
    )
    assert list_response.status_code == 403
    assert detail_response.status_code == 403
    assert patch_response.status_code == 403


@pytest.mark.asyncio
async def test_request_isolation_between_clients(
    api_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed(db_session)
    first = await api_client.post(
        "/api/requests",
        json=REQUEST_BODY,
        headers=auth_header(CLIENT_ID),
    )
    second = await api_client.post(
        "/api/requests",
        json={**REQUEST_BODY, "description": "Second client request text."},
        headers=auth_header(OTHER_CLIENT_ID, username="other"),
    )
    first_id = first.json()["id"]
    second_id = second.json()["id"]

    foreign = await api_client.get(
        f"/api/requests/{second_id}",
        headers=auth_header(CLIENT_ID),
    )
    assert foreign.status_code == 404

    mine = await api_client.get("/api/requests/my", headers=auth_header(CLIENT_ID))
    assert mine.status_code == 200
    ids = [item["id"] for item in mine.json()]
    assert first_id in ids
    assert second_id not in ids


@pytest.mark.asyncio
async def test_admin_updates_status_including_cancel_and_reopen(
    api_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await _seed(db_session)
    created = await api_client.post(
        "/api/requests",
        json=REQUEST_BODY,
        headers=auth_header(CLIENT_ID),
    )
    request_id = created.json()["id"]
    admin_headers = auth_header(ADMIN_ID, username="admin")

    estimating = await api_client.patch(
        f"/api/admin/requests/{request_id}/status",
        json={"status": "estimating", "admin_comment": "Need a short brief"},
        headers=admin_headers,
    )
    assert estimating.status_code == 200
    assert estimating.json()["status"] == "estimating"
    assert estimating.json()["admin_comment"] == "Need a short brief"

    done = await api_client.patch(
        f"/api/admin/requests/{request_id}/status",
        json={"status": "done"},
        headers=admin_headers,
    )
    assert done.status_code == 200
    assert done.json()["status"] == "done"

    reopened = await api_client.patch(
        f"/api/admin/requests/{request_id}/status",
        json={"status": "in_progress"},
        headers=admin_headers,
    )
    assert reopened.status_code == 200
    assert reopened.json()["status"] == "in_progress"

    cancelled = await api_client.patch(
        f"/api/admin/requests/{request_id}/status",
        json={"status": "cancelled"},
        headers=admin_headers,
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    stored = await db_session.scalar(select(Request).where(Request.id == request_id))
    assert stored is not None
    await db_session.refresh(stored)
    assert stored.status == "cancelled"
