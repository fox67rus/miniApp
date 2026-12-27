"""Create or update Mini App users from validated Telegram profiles."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from app.security.telegram_auth import TelegramUser


async def upsert_user(session: AsyncSession, profile: TelegramUser) -> User:
    """Insert or refresh a user row keyed by telegram_id."""
    result = await session.execute(select(User).where(User.telegram_id == profile.telegram_id))
    user = result.scalar_one_or_none()
    now = datetime.now(UTC)
    if user is None:
        user = User(
            telegram_id=profile.telegram_id,
            username=profile.username,
            first_name=profile.first_name,
            last_name=profile.last_name,
            created_at=now,
            updated_at=now,
        )
        session.add(user)
        await session.flush()
        return user

    user.username = profile.username
    user.first_name = profile.first_name
    user.last_name = profile.last_name
    user.updated_at = now
    await session.flush()
    return user
