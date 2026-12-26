"""Pydantic schemas for Stage 1 API responses."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    """Successful health payload."""

    status: str = "ok"


class HealthErrorResponse(BaseModel):
    """Health payload when PostgreSQL is unavailable."""

    status: str = "error"
    detail: str = "database unavailable"


class ServiceTypeOut(BaseModel):
    """Public calculator service type."""

    model_config = ConfigDict(from_attributes=True)

    slug: str
    title: str
    short_description: str
    base_price_rub: int
    base_days_min: int
    base_days_max: int
    emoji: str
    sort_order: int


class ServiceOptionOut(BaseModel):
    """Public calculator option."""

    model_config = ConfigDict(from_attributes=True)

    slug: str
    title: str
    description: str
    price_add_rub: int
    price_multiplier: Decimal
    days_add_min: int
    days_add_max: int
    days_multiplier: Decimal
    applicable_service_slugs: list[str] = Field(default_factory=list)
    sort_order: int


class CalculatorConfigResponse(BaseModel):
    """Catalog payload for the Mini App calculator."""

    services: list[ServiceTypeOut]
    options: list[ServiceOptionOut]
