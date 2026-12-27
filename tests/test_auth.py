"""initData validation and role tests."""

import time

import pytest
from httpx import AsyncClient

from tests.init_data import ADMIN_ID, CLIENT_ID, auth_header, make_init_data


@pytest.mark.asyncio
async def test_me_requires_init_data(api_client: AsyncClient) -> None:
    response = await api_client.get("/api/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_rejects_invalid_hash(api_client: AsyncClient) -> None:
    init_data = make_init_data(CLIENT_ID)
    tampered = init_data.replace("hash=", "hash=00")
    response = await api_client.get("/api/me", headers={"X-Telegram-Init-Data": tampered})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_rejects_tampered_user_id(api_client: AsyncClient) -> None:
    init_data = make_init_data(CLIENT_ID)
    tampered = init_data.replace(str(CLIENT_ID), str(CLIENT_ID + 1), 1)
    response = await api_client.get("/api/me", headers={"X-Telegram-Init-Data": tampered})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_rejects_expired_auth_date(api_client: AsyncClient) -> None:
    headers = auth_header(CLIENT_ID, auth_date=int(time.time()) - 3601)
    response = await api_client.get("/api/me", headers=headers)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_client_and_admin_roles(api_client: AsyncClient) -> None:
    client_response = await api_client.get("/api/me", headers=auth_header(CLIENT_ID))
    assert client_response.status_code == 200
    assert client_response.json()["role"] == "client"
    assert client_response.json()["telegram_id"] == CLIENT_ID

    admin_response = await api_client.get(
        "/api/me", headers=auth_header(ADMIN_ID, username="admin")
    )
    assert admin_response.status_code == 200
    assert admin_response.json()["role"] == "admin"
    assert admin_response.json()["telegram_id"] == ADMIN_ID
