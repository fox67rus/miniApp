"""Calculator catalog endpoint tests."""

from decimal import Decimal

import pytest
from app.db.seed import SERVICE_OPTIONS, SERVICE_TYPES, seed_catalog
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_calculator_config_returns_appendix_catalog(
    api_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await seed_catalog(db_session)

    response = await api_client.get("/api/calculator/config")
    assert response.status_code == 200
    payload = response.json()

    assert len(payload["services"]) == 5
    assert len(payload["options"]) == 7

    services_by_slug = {item["slug"]: item for item in payload["services"]}
    for expected in SERVICE_TYPES:
        actual = services_by_slug[expected["slug"]]
        assert actual["title"] == expected["title"]
        assert actual["emoji"] == expected["emoji"]
        assert actual["base_price_rub"] == expected["base_price_rub"]
        assert actual["base_days_min"] == expected["base_days_min"]
        assert actual["base_days_max"] == expected["base_days_max"]
        assert actual["short_description"] == expected["short_description"]

    options_by_slug = {item["slug"]: item for item in payload["options"]}
    for expected in SERVICE_OPTIONS:
        actual = options_by_slug[expected["slug"]]
        assert actual["title"] == expected["title"]
        assert actual["price_add_rub"] == expected["price_add_rub"]
        assert Decimal(str(actual["price_multiplier"])) == expected["price_multiplier"]
        assert actual["days_add_min"] == expected["days_add_min"]
        assert actual["days_add_max"] == expected["days_add_max"]
        assert Decimal(str(actual["days_multiplier"])) == expected["days_multiplier"]
        assert actual["applicable_service_slugs"] == expected["applicable_service_slugs"]

    assert "price_min" not in payload["services"][0]
    assert "price_max" not in payload["services"][0]
