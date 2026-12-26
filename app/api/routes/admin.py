"""Admin request endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.schemas import AdminRequestOut, RequestStatusUpdate
from app.db.base import get_session
from app.db.models import Request, RequestStatus
from app.security.telegram_auth import TelegramUser, require_admin
from app.services.notifications import notify_status_changed

router = APIRouter(prefix="/api/admin/requests", tags=["admin"])

ALLOWED_STATUSES = {item.value for item in RequestStatus}


def _to_admin_out(request: Request) -> AdminRequestOut:
    user = request.user
    return AdminRequestOut(
        id=request.id,
        service_title_snapshot=request.service_title_snapshot,
        selected_options_snapshot=request.selected_options_snapshot,
        estimated_price_rub=request.estimated_price_rub,
        estimated_days_min=request.estimated_days_min,
        estimated_days_max=request.estimated_days_max,
        description=request.description,
        extra_contact=request.extra_contact,
        status=request.status,
        admin_comment=request.admin_comment,
        created_at=request.created_at,
        updated_at=request.updated_at,
        user_id=user.id,
        telegram_id=user.telegram_id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
    )


@router.get("", response_model=list[AdminRequestOut])
async def list_admin_requests(
    status_filter: str | None = Query(default=None, alias="status"),
    _admin: TelegramUser = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
) -> list[AdminRequestOut]:
    """Return all requests, optionally filtered by status."""
    if status_filter is not None and status_filter not in ALLOWED_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Unknown status",
        )
    stmt = select(Request).options(selectinload(Request.user)).order_by(Request.created_at.desc())
    if status_filter is not None:
        stmt = stmt.where(Request.status == status_filter)
    result = await session.execute(stmt)
    return [_to_admin_out(item) for item in result.scalars().all()]


@router.get("/{request_id}", response_model=AdminRequestOut)
async def get_admin_request(
    request_id: int,
    _admin: TelegramUser = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
) -> AdminRequestOut:
    """Return full details for any request."""
    result = await session.execute(
        select(Request).options(selectinload(Request.user)).where(Request.id == request_id)
    )
    request = result.scalar_one_or_none()
    if request is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    return _to_admin_out(request)


@router.patch("/{request_id}/status", response_model=AdminRequestOut)
async def update_request_status(
    request_id: int,
    payload: RequestStatusUpdate,
    _admin: TelegramUser = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
) -> AdminRequestOut:
    """Set any allowed status. Comment is optional. No transition graph."""
    if payload.status not in ALLOWED_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Unknown status",
        )
    result = await session.execute(
        select(Request).options(selectinload(Request.user)).where(Request.id == request_id)
    )
    request = result.scalar_one_or_none()
    if request is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    request.status = payload.status
    if payload.admin_comment is not None:
        request.admin_comment = payload.admin_comment
    await session.commit()
    await session.refresh(request)
    await session.refresh(request.user)
    await notify_status_changed(request, request.user)
    return _to_admin_out(request)
