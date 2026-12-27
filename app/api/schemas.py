"""Pydantic schemas for API requests and responses."""

from datetime import datetime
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


class MeResponse(BaseModel):
    """Authenticated Mini App profile and server-side role."""

    telegram_id: int
    username: str | None
    first_name: str
    last_name: str | None
    role: str


class RequestCreate(BaseModel):
    """Client payload for creating a request. Price and days are ignored if sent."""

    model_config = ConfigDict(extra="ignore")

    service_slug: str
    option_slugs: list[str] = Field(default_factory=list)
    description: str = Field(min_length=10, max_length=1500)
    extra_contact: str | None = Field(default=None, max_length=200)


class SelectedOptionSnapshot(BaseModel):
    """Stored option snapshot."""

    slug: str
    title: str
    price_add_rub: int


class RequestOut(BaseModel):
    """Request payload returned to the owning client."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    service_title_snapshot: str
    selected_options_snapshot: list[SelectedOptionSnapshot]
    estimated_price_rub: int
    estimated_days_min: int
    estimated_days_max: int
    description: str
    extra_contact: str | None
    status: str
    admin_comment: str | None
    created_at: datetime
    updated_at: datetime


class AdminRequestOut(RequestOut):
    """Admin request payload with client contact fields."""

    user_id: int
    telegram_id: int
    username: str | None
    first_name: str
    last_name: str | None


class RequestStatusUpdate(BaseModel):
    """Admin status change. Comment is optional."""

    status: str
    admin_comment: str | None = Field(default=None, max_length=500)
