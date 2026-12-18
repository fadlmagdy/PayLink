from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.fees.service import calculate_fee


def create_service(fee_type, fee_value, min_amount=None, max_amount=None):
    return SimpleNamespace(
        fee_type=fee_type,
        fee_value=Decimal(fee_value),
        min_amount=Decimal(min_amount) if min_amount else None,
        max_amount=Decimal(max_amount) if max_amount else None,
    )


def create_biller(promo_start_at=None, promo_end_at=None):
    return SimpleNamespace(
        promo_start_at=promo_start_at,
        promo_end_at=promo_end_at,
    )


def test_fixed_fee():
    service = create_service("fixed", "5.00")
    biller = create_biller()

    result = calculate_fee(service, biller, Decimal(100))

    assert result == Decimal("5.00")


def test_percentage_fee():
    service = create_service("percentage", "1.5")
    biller = create_biller()

    result = calculate_fee(service, biller, Decimal(200))

    assert result == Decimal("3.00")

def test_zero_amount():
    service = create_service("fixed", "5.00")
    biller = create_biller()

    with pytest.raises(ValueError):
        calculate_fee(service, biller, Decimal(0))


def test_negative_amount():
    service = create_service("fixed", "5.00")
    biller = create_biller()

    with pytest.raises(ValueError):
        calculate_fee(service, biller, Decimal(-10))


def test_amount_below_minimum():
    service = create_service("fixed", "5.00", min_amount="50")
    biller = create_biller()

    with pytest.raises(ValueError):
        calculate_fee(service, biller, Decimal(40))


def test_amount_above_maximum():
    service = create_service("fixed", "5.00", max_amount="500")
    biller = create_biller()

    with pytest.raises(ValueError):
        calculate_fee(service, biller, Decimal(600))



def test_active_promotion():
    now = datetime.now(UTC)

    service = create_service("fixed", "5.00")
    biller = create_biller(
        promo_start_at=now - timedelta(hours=1),
        promo_end_at=now + timedelta(hours=1),
    )

    result = calculate_fee(service, biller, Decimal(100))

    assert result == Decimal("0.00")


def test_inactive_promotion():
    now = datetime.now(UTC)

    service = create_service("fixed", "5.00")
    biller = create_biller(
        promo_start_at=now - timedelta(days=2),
        promo_end_at=now - timedelta(days=1),
    )

    result = calculate_fee(service, biller, Decimal(100))

    assert result == Decimal("5.00")


def test_tiered_fee_not_implemented():
    service = create_service("tiered", "5.00")
    biller = create_biller()

    with pytest.raises(NotImplementedError):
        calculate_fee(service, biller, Decimal(100))


def test_invalid_fee_type():
    service = create_service("unknown", "5.00")
    biller = create_biller()

    with pytest.raises(ValueError):
        calculate_fee(service, biller, Decimal(100))


def test_percentage_fee_rounding():
    service = create_service("percentage", "1.5")
    biller = create_biller()

    result = calculate_fee(service, biller, Decimal("10.05"))

    assert result == Decimal("0.15")