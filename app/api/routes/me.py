"""Current user profile endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import MeResponse
from app.db.base import get_session
from app.db.users import upsert_user
from app.security.telegram_auth import TelegramUser, require_user

router = APIRouter(prefix="/api", tags=["me"])


@router.get("/me", response_model=MeResponse)
async def get_me(
    profile: TelegramUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> MeResponse:
    """Return the validated Telegram profile and persist the user."""
    await upsert_user(session, profile)
    await session.commit()
    return MeResponse(
        telegram_id=profile.telegram_id,
        username=profile.username,
        first_name=profile.first_name,
        last_name=profile.last_name,
        role=profile.role,
    )
