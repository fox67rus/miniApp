"""Server-side estimate formula tests."""

from decimal import Decimal

from app.db.models import ServiceOption, ServiceType
from app.services.calculator import compute_estimate, round_price_to_500


def _service(**overrides) -> ServiceType:
    payload = {
        "slug": "telegram-mini-app",
        "title": "Telegram Mini App",
        "short_description": "demo",
        "base_price_rub": 20000,
        "base_days_min": 7,
        "base_days_max": 12,
        "emoji": "📱",
        "sort_order": 1,
        "is_active": True,
    }
    payload.update(overrides)
    return ServiceType(**payload)


def _option(**overrides) -> ServiceOption:
    payload = {
        "slug": "db-and-admin",
        "title": "DB",
        "description": "",
        "price_add_rub": 6000,
        "price_multiplier": Decimal("1.00"),
        "days_add_min": 2,
        "days_add_max": 4,
        "days_multiplier": Decimal("1.00"),
        "applicable_service_slugs": [],
        "sort_order": 1,
        "is_active": True,
    }
    payload.update(overrides)
    return ServiceOption(**payload)


def test_round_price_half_up_to_500() -> None:
    assert round_price_to_500(Decimal("1250")) == 1500
    assert round_price_to_500(Decimal("1249")) == 1000
    assert round_price_to_500(Decimal("32500")) == 32500


def test_estimate_adds_options_then_multiplies() -> None:
    service = _service()
    options = [
        _option(),
        _option(
            slug="urgent-start",
            title="Urgent",
            price_add_rub=0,
            price_multiplier=Decimal("1.25"),
            days_add_min=0,
            days_add_max=0,
            days_multiplier=Decimal("0.75"),
        ),
    ]
    estimate = compute_estimate(service, options)
    # (20000 + 6000 + 0) * 1.25 = 32500
    assert estimate.estimated_price_rub == 32500
    # min (7+2)*0.75 = 6.75 -> 7; max (12+4)*0.75 = 12
    assert estimate.estimated_days_min == 7
    assert estimate.estimated_days_max == 12


def test_estimate_clamps_days_to_minimum_two() -> None:
    service = _service(base_days_min=1, base_days_max=1)
    option = _option(
        slug="urgent-start",
        price_add_rub=0,
        days_add_min=0,
        days_add_max=0,
        days_multiplier=Decimal("0.75"),
        price_multiplier=Decimal("1.00"),
    )
    estimate = compute_estimate(service, [option])
    assert estimate.estimated_days_min == 2
    assert estimate.estimated_days_max == 2
    assert estimate.estimated_days_max >= estimate.estimated_days_min
