"""Client request endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import RequestCreate, RequestOut
from app.db.base import get_session
from app.db.models import Request, RequestStatus, ServiceOption, ServiceType, User
from app.db.users import upsert_user
from app.security.telegram_auth import TelegramUser, require_user
from app.services.calculator import compute_estimate
from app.services.notifications import notify_request_created

router = APIRouter(prefix="/api/requests", tags=["requests"])


async def _current_db_user(session: AsyncSession, profile: TelegramUser) -> User:
    user = await upsert_user(session, profile)
    return user


async def _load_catalog(
    session: AsyncSession,
    service_slug: str,
    option_slugs: list[str],
) -> tuple[ServiceType, list[ServiceOption]]:
    service_result = await session.execute(
        select(ServiceType).where(
            ServiceType.slug == service_slug,
            ServiceType.is_active.is_(True),
        )
    )
    service = service_result.scalar_one_or_none()
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Unknown service",
        )

    unique_slugs = list(dict.fromkeys(option_slugs))
    if not unique_slugs:
        return service, []

    options_result = await session.execute(
        select(ServiceOption).where(
            ServiceOption.slug.in_(unique_slugs),
            ServiceOption.is_active.is_(True),
        )
    )
    options = list(options_result.scalars().all())
    found = {option.slug for option in options}
    missing = [slug for slug in unique_slugs if slug not in found]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Unknown option",
        )
    options.sort(key=lambda item: unique_slugs.index(item.slug))
    return service, options


@router.post("", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
async def create_request(
    payload: RequestCreate,
    profile: TelegramUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> Request:
    """Create a request with a server-side estimate."""
    user = await _current_db_user(session, profile)
    service, options = await _load_catalog(session, payload.service_slug, payload.option_slugs)
    estimate = compute_estimate(service, options)
    request = Request(
        user_id=user.id,
        service_type_id=service.id,
        service_title_snapshot=service.title,
        selected_options_snapshot=[
            {
                "slug": option.slug,
                "title": option.title,
                "price_add_rub": option.price_add_rub,
            }
            for option in options
        ],
        estimated_price_rub=estimate.estimated_price_rub,
        estimated_days_min=estimate.estimated_days_min,
        estimated_days_max=estimate.estimated_days_max,
        description=payload.description,
        extra_contact=payload.extra_contact,
        status=RequestStatus.NEW.value,
    )
    session.add(request)
    await session.commit()
    await session.refresh(request)
    await notify_request_created(request, user)
    return request


@router.get("/my", response_model=list[RequestOut])
async def list_my_requests(
    profile: TelegramUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> list[Request]:
    """Return the current user's requests, newest first."""
    user = await _current_db_user(session, profile)
    await session.commit()
    result = await session.execute(
        select(Request).where(Request.user_id == user.id).order_by(Request.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/{request_id}", response_model=RequestOut)
async def get_my_request(
    request_id: int,
    profile: TelegramUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> Request:
    """Return one request if it belongs to the current user."""
    user = await _current_db_user(session, profile)
    await session.commit()
    result = await session.execute(select(Request).where(Request.id == request_id))
    request = result.scalar_one_or_none()
    if request is None or request.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    return request
