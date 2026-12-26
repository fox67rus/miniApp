"""Idempotent catalog seed from Appendix 1 of the approved spec."""

from __future__ import annotations

import asyncio
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import get_session_factory
from app.db.models import ServiceOption, ServiceType

SERVICE_TYPES: list[dict] = [
    {
        "slug": "telegram-bot",
        "title": "Telegram-бот",
        "emoji": "🤖",
        "base_price_rub": 12000,
        "base_days_min": 4,
        "base_days_max": 7,
        "short_description": (
            "Бот на `aiogram 3` с меню, заявками, уведомлениями и базовой логикой"
        ),
        "sort_order": 1,
        "is_active": True,
    },
    {
        "slug": "telegram-mini-app",
        "title": "Telegram Mini App",
        "emoji": "📱",
        "base_price_rub": 20000,
        "base_days_min": 7,
        "base_days_max": 12,
        "short_description": ("Веб-приложение внутри Telegram с каталогом, формой или кабинетом"),
        "sort_order": 2,
        "is_active": True,
    },
    {
        "slug": "ai-assistant",
        "title": "ИИ-ассистент",
        "emoji": "🧠",
        "base_price_rub": 18000,
        "base_days_min": 6,
        "base_days_max": 10,
        "short_description": (
            "Бот с ответами по базе знаний, прайсу и передачей сложных вопросов менеджеру"
        ),
        "sort_order": 3,
        "is_active": True,
    },
    {
        "slug": "website-landing",
        "title": "Сайт / лендинг",
        "emoji": "🌐",
        "base_price_rub": 15000,
        "base_days_min": 5,
        "base_days_max": 9,
        "short_description": "Компактный сайт или лендинг с формой заявок и адаптивной вёрсткой",
        "sort_order": 4,
        "is_active": True,
    },
    {
        "slug": "automation",
        "title": "Автоматизация",
        "emoji": "⚙️",
        "base_price_rub": 10000,
        "base_days_min": 3,
        "base_days_max": 6,
        "short_description": (
            "Связка сервисов, парсинг, отчёты, уведомления и автоматические сценарии"
        ),
        "sort_order": 5,
        "is_active": True,
    },
]

# Appendix 1 does not define option descriptions; keep the field empty.
SERVICE_OPTIONS: list[dict] = [
    {
        "slug": "api-crm-integration",
        "title": "Интеграция с внешним API / CRM / Google Таблицами",
        "description": "",
        "price_add_rub": 5000,
        "price_multiplier": Decimal("1.00"),
        "days_add_min": 2,
        "days_add_max": 4,
        "days_multiplier": Decimal("1.00"),
        "applicable_service_slugs": [],
        "sort_order": 1,
        "is_active": True,
    },
    {
        "slug": "db-and-admin",
        "title": "База данных (PostgreSQL) и панель управления / админка",
        "description": "",
        "price_add_rub": 6000,
        "price_multiplier": Decimal("1.00"),
        "days_add_min": 2,
        "days_add_max": 4,
        "days_multiplier": Decimal("1.00"),
        "applicable_service_slugs": [],
        "sort_order": 2,
        "is_active": True,
    },
    {
        "slug": "vps-deploy-https",
        "title": "Деплой на VPS, Docker Compose и настройка HTTPS",
        "description": "",
        "price_add_rub": 3000,
        "price_multiplier": Decimal("1.00"),
        "days_add_min": 1,
        "days_add_max": 2,
        "days_multiplier": Decimal("1.00"),
        "applicable_service_slugs": [],
        "sort_order": 3,
        "is_active": True,
    },
    {
        "slug": "llm-rag-module",
        "title": "Подключение ИИ-модели / поиска по документам",
        "description": "",
        "price_add_rub": 7000,
        "price_multiplier": Decimal("1.00"),
        "days_add_min": 3,
        "days_add_max": 5,
        "days_multiplier": Decimal("1.00"),
        "applicable_service_slugs": [
            "telegram-bot",
            "telegram-mini-app",
            "website-landing",
            "automation",
        ],
        "sort_order": 4,
        "is_active": True,
    },
    {
        "slug": "online-payments",
        "title": "Подключение онлайн-оплаты (ЮKassa / Telegram Payments / СБП)",
        "description": "",
        "price_add_rub": 6000,
        "price_multiplier": Decimal("1.00"),
        "days_add_min": 2,
        "days_add_max": 3,
        "days_multiplier": Decimal("1.00"),
        "applicable_service_slugs": [
            "telegram-bot",
            "telegram-mini-app",
            "website-landing",
        ],
        "sort_order": 5,
        "is_active": True,
    },
    {
        "slug": "tz-and-docs",
        "title": "Подготовка ТЗ и инструкции по эксплуатации",
        "description": "",
        "price_add_rub": 3000,
        "price_multiplier": Decimal("1.00"),
        "days_add_min": 1,
        "days_add_max": 2,
        "days_multiplier": Decimal("1.00"),
        "applicable_service_slugs": [],
        "sort_order": 6,
        "is_active": True,
    },
    {
        "slug": "urgent-start",
        "title": "Срочный старт (приоритетная разработка)",
        "description": "",
        "price_add_rub": 0,
        "price_multiplier": Decimal("1.25"),
        "days_add_min": 0,
        "days_add_max": 0,
        "days_multiplier": Decimal("0.75"),
        "applicable_service_slugs": [],
        "sort_order": 7,
        "is_active": True,
    },
]


async def upsert_service_types(session: AsyncSession) -> None:
    """Insert or update service types by slug."""
    for payload in SERVICE_TYPES:
        result = await session.execute(
            select(ServiceType).where(ServiceType.slug == payload["slug"])
        )
        row = result.scalar_one_or_none()
        if row is None:
            session.add(ServiceType(**payload))
            continue
        for field, value in payload.items():
            setattr(row, field, value)


async def upsert_service_options(session: AsyncSession) -> None:
    """Insert or update service options by slug."""
    for payload in SERVICE_OPTIONS:
        result = await session.execute(
            select(ServiceOption).where(ServiceOption.slug == payload["slug"])
        )
        row = result.scalar_one_or_none()
        if row is None:
            session.add(ServiceOption(**payload))
            continue
        for field, value in payload.items():
            setattr(row, field, value)


async def seed_catalog(session: AsyncSession) -> None:
    """Upsert the catalog and commit."""
    await upsert_service_types(session)
    await upsert_service_options(session)
    await session.commit()


async def run_seed() -> None:
    """Open a session and seed the catalog."""
    session_factory = get_session_factory()
    async with session_factory() as session:
        await seed_catalog(session)


def main() -> None:
    """CLI entry point: python -m app.db.seed."""
    asyncio.run(run_seed())


if __name__ == "__main__":
    main()
