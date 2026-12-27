"""Idempotent seed tests."""

from decimal import Decimal

import pytest
from app.db.models import ServiceOption, ServiceType
from app.db.seed import SERVICE_OPTIONS, SERVICE_TYPES, seed_catalog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_seed_is_idempotent_and_updates_existing_row(
    db_session: AsyncSession,
    clean_catalog: None,
) -> None:
    await seed_catalog(db_session)

    types_count = await db_session.scalar(select(func.count()).select_from(ServiceType))
    options_count = await db_session.scalar(select(func.count()).select_from(ServiceOption))
    assert types_count == 5
    assert options_count == 7

    stale = await db_session.scalar(select(ServiceType).where(ServiceType.slug == "telegram-bot"))
    assert stale is not None
    stale.base_price_rub = 1
    stale.title = "stale title"
    stale.short_description = "stale description"
    await db_session.commit()

    stale_option = await db_session.scalar(
        select(ServiceOption).where(ServiceOption.slug == "urgent-start")
    )
    assert stale_option is not None
    stale_option.price_multiplier = Decimal("9.99")
    stale_option.title = "stale option"
    await db_session.commit()

    await seed_catalog(db_session)
    await seed_catalog(db_session)

    types_count = await db_session.scalar(select(func.count()).select_from(ServiceType))
    options_count = await db_session.scalar(select(func.count()).select_from(ServiceOption))
    assert types_count == 5
    assert options_count == 7

    restored = await db_session.scalar(
        select(ServiceType).where(ServiceType.slug == "telegram-bot")
    )
    assert restored is not None
    expected_type = next(item for item in SERVICE_TYPES if item["slug"] == "telegram-bot")
    assert restored.base_price_rub == expected_type["base_price_rub"]
    assert restored.title == expected_type["title"]
    assert restored.short_description == expected_type["short_description"]

    restored_option = await db_session.scalar(
        select(ServiceOption).where(ServiceOption.slug == "urgent-start")
    )
    assert restored_option is not None
    expected_option = next(item for item in SERVICE_OPTIONS if item["slug"] == "urgent-start")
    assert restored_option.price_multiplier == expected_option["price_multiplier"]
    assert restored_option.title == expected_option["title"]


def test_seed_catalog_texts_are_plain() -> None:
    texts: list[str] = []
    for item in SERVICE_TYPES:
        texts.extend([item["title"], item["short_description"]])
    for item in SERVICE_OPTIONS:
        texts.extend([item["title"], item["description"]])
    for value in texts:
        assert "`" not in value
        assert "**" not in value
    bot = next(item for item in SERVICE_TYPES if item["slug"] == "telegram-bot")
    assert bot["short_description"] == (
        "Бот на aiogram 3 с меню, заявками, уведомлениями и базовой логикой"
    )
