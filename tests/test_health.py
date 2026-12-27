"""Health endpoint tests."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_ok(api_client: AsyncClient) -> None:
    response = await api_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_health_database_unavailable(api_client: AsyncClient) -> None:
    with patch("app.api.main.get_session_factory") as mocked_factory:
        mocked_factory.side_effect = RuntimeError("database unavailable")
        response = await api_client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "detail": "database unavailable"}


@pytest.mark.asyncio
async def test_health_select_failure(api_client: AsyncClient) -> None:
    failing_session = AsyncMock()
    failing_session.execute.side_effect = RuntimeError("connection lost")
    failing_session.__aenter__.return_value = failing_session
    failing_session.__aexit__.return_value = None

    with patch("app.api.main.get_session_factory", return_value=lambda: failing_session):
        response = await api_client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "detail": "database unavailable"}
