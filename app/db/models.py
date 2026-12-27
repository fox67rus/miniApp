"""SQLAlchemy models for users, catalog, and requests."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class RequestStatus(StrEnum):
    """Allowed request lifecycle statuses."""

    NEW = "new"
    ESTIMATING = "estimating"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


class User(Base):
    """Telegram user who opened the Mini App or submitted a request."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    first_name: Mapped[str] = mapped_column(String(255), nullable=False)
    last_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    requests: Mapped[list["Request"]] = relationship(back_populates="user")


class ServiceType(Base):
    """Calculator project type."""

    __tablename__ = "service_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    short_description: Mapped[str] = mapped_column(Text, nullable=False)
    base_price_rub: Mapped[int] = mapped_column(Integer, nullable=False)
    base_days_min: Mapped[int] = mapped_column(Integer, nullable=False)
    base_days_max: Mapped[int] = mapped_column(Integer, nullable=False)
    emoji: Mapped[str] = mapped_column(String(16), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    requests: Mapped[list["Request"]] = relationship(back_populates="service_type")


class ServiceOption(Base):
    """Calculator add-on option."""

    __tablename__ = "service_options"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    price_add_rub: Mapped[int] = mapped_column(Integer, nullable=False)
    price_multiplier: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("1.00"),
        server_default="1.00",
    )
    days_add_min: Mapped[int] = mapped_column(Integer, nullable=False)
    days_add_max: Mapped[int] = mapped_column(Integer, nullable=False)
    days_multiplier: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("1.00"),
        server_default="1.00",
    )
    applicable_service_slugs: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Request(Base):
    """Client project request with a price and duration snapshot."""

    __tablename__ = "requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    service_type_id: Mapped[int] = mapped_column(
        ForeignKey("service_types.id"),
        nullable=False,
        index=True,
    )
    service_title_snapshot: Mapped[str] = mapped_column(String(255), nullable=False)
    selected_options_snapshot: Mapped[list[dict]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    estimated_price_rub: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_days_min: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_days_max: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    extra_contact: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=RequestStatus.NEW.value,
        server_default=RequestStatus.NEW.value,
    )
    admin_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user: Mapped[User] = relationship(back_populates="requests")
    service_type: Mapped[ServiceType] = relationship(back_populates="requests")
