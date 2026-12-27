"""Shared pytest fixtures. External network calls are not used."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://miniapp:miniapp@localhost:5432/miniapp_test",
)
os.environ.setdefault("BOT_TOKEN", "test-bot-token")
os.environ.setdefault("ADMIN_TELEGRAM_IDS", "1001")
os.environ.setdefault("WEBAPP_URL", "https://example.test/miniapp")
os.environ.setdefault("LOG_LEVEL", "WARNING")

from alembic import command
from alembic.config import Config
from app.config import get_settings
from app.db.base import Base, dispose_engine, get_session
from app.db.seed import seed_catalog


def _alembic_config() -> Config:
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", get_settings().database_url)
    return config


@pytest.fixture(scope="session", autouse=True)
def apply_migrations() -> None:
    """Apply Alembic migrations to the test database."""
    get_settings.cache_clear()
    command.upgrade(_alembic_config(), "head")


@pytest.fixture(autouse=True)
def mock_telegram_send(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    """Prevent live Telegram Bot API calls and token validation."""
    mock = AsyncMock()

    class DummySession:
        async def close(self) -> None:
            return None

    class DummyBot:
        def __init__(self, *args, **kwargs) -> None:
            self.session = DummySession()

        async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
            await mock(chat_id, text, reply_markup=reply_markup)

        async def set_chat_menu_button(self, *args, **kwargs):
            return True

    monkeypatch.setattr("app.services.notifications.Bot", DummyBot)
    return mock


@pytest.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """Yield a clean session bound to the test database."""
    engine = create_async_engine(get_settings().database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
    await engine.dispose()


@pytest.fixture
async def seeded_session(db_session: AsyncSession) -> AsyncIterator[AsyncSession]:
    """Seed the catalog before a test."""
    await seed_catalog(db_session)
    yield db_session


@pytest.fixture
async def api_client(db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    """HTTP client against the FastAPI app."""
    from app.api.main import app

    await db_session.execute(text("TRUNCATE requests, users RESTART IDENTITY CASCADE"))
    await db_session.commit()
    await dispose_engine()
    get_settings.cache_clear()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    await dispose_engine()


@pytest.fixture
async def clean_catalog(db_session: AsyncSession) -> AsyncIterator[None]:
    """Remove catalog rows so seed tests start from a known state."""
    await db_session.execute(
        text("TRUNCATE service_options, service_types RESTART IDENTITY CASCADE")
    )
    await db_session.commit()
    yield
    await db_session.execute(
        text("TRUNCATE service_options, service_types RESTART IDENTITY CASCADE")
    )
    await db_session.commit()


# Imported for pytest collection side effects in table-existence tests.
_ = Base
_ = get_session
