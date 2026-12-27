"""Server-side estimate: single starting price and working-day range."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.db.models import ServiceOption, ServiceType

PRICE_STEP = Decimal(500)
MIN_DAYS = 2


@dataclass(frozen=True)
class Estimate:
    """Computed starting price and duration."""

    estimated_price_rub: int
    estimated_days_min: int
    estimated_days_max: int


def round_half_up(value: Decimal) -> int:
    """Round to the nearest integer; halves go away from zero / upward for positives."""
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def round_price_to_500(value: Decimal) -> int:
    """Round to the nearest 500 RUB; halves go upward."""
    steps = (value / PRICE_STEP).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(steps * PRICE_STEP)


def compute_estimate(service: ServiceType, options: list[ServiceOption]) -> Estimate:
    """Apply the estimate formula with customer rounding rules."""
    price = Decimal(service.base_price_rub)
    days_min = Decimal(service.base_days_min)
    days_max = Decimal(service.base_days_max)

    price_multiplier = Decimal("1")
    days_multiplier = Decimal("1")
    for option in options:
        price += Decimal(option.price_add_rub)
        days_min += Decimal(option.days_add_min)
        days_max += Decimal(option.days_add_max)
        price_multiplier *= Decimal(option.price_multiplier)
        days_multiplier *= Decimal(option.days_multiplier)

    price *= price_multiplier
    days_min *= days_multiplier
    days_max *= days_multiplier

    estimated_price = round_price_to_500(price)
    estimated_days_min = max(MIN_DAYS, round_half_up(days_min))
    estimated_days_max = max(MIN_DAYS, round_half_up(days_max))
    if estimated_days_max < estimated_days_min:
        estimated_days_max = estimated_days_min

    return Estimate(
        estimated_price_rub=estimated_price,
        estimated_days_min=estimated_days_min,
        estimated_days_max=estimated_days_max,
    )
