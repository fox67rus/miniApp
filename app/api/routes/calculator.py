"""Public calculator catalog endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import CalculatorConfigResponse, ServiceOptionOut, ServiceTypeOut
from app.db.base import get_session
from app.db.models import ServiceOption, ServiceType

router = APIRouter(prefix="/api/calculator", tags=["calculator"])


@router.get("/config", response_model=CalculatorConfigResponse)
async def get_calculator_config(
    session: AsyncSession = Depends(get_session),
) -> CalculatorConfigResponse:
    """Return active project types and options. No Telegram auth required."""
    services_result = await session.execute(
        select(ServiceType)
        .where(ServiceType.is_active.is_(True))
        .order_by(ServiceType.sort_order, ServiceType.id)
    )
    options_result = await session.execute(
        select(ServiceOption)
        .where(ServiceOption.is_active.is_(True))
        .order_by(ServiceOption.sort_order, ServiceOption.id)
    )
    services = [ServiceTypeOut.model_validate(row) for row in services_result.scalars().all()]
    options = [ServiceOptionOut.model_validate(row) for row in options_result.scalars().all()]
    return CalculatorConfigResponse(services=services, options=options)
