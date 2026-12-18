from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.fees.service import (
    calculate_agent_commission,
    calculate_fee,
    calculate_fee_breakdown,
)


def create_service(fee_type, fee_value, min_amount=None, max_amount=None, tiers=None):
    return SimpleNamespace(
        fee_type=fee_type,
        fee_value=Decimal(fee_value) if fee_value is not None else None,
        min_amount=Decimal(min_amount) if min_amount is not None else None,
        max_amount=Decimal(max_amount) if max_amount is not None else None,
        tiers=tiers,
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

    result = calculate_fee(service, biller, Decimal(100), now=now)

    assert result == Decimal("0.00")


def test_inactive_promotion():
    now = datetime.now(UTC)

    service = create_service("fixed", "5.00")
    biller = create_biller(
        promo_start_at=now - timedelta(days=2),
        promo_end_at=now - timedelta(days=1),
    )

    result = calculate_fee(service, biller, Decimal(100), now=now)

    assert result == Decimal("5.00")


def test_promotion_missing_end_date_is_inactive():
    now = datetime.now(UTC)

    service = create_service("fixed", "5.00")
    biller = create_biller(promo_start_at=now - timedelta(hours=1), promo_end_at=None)

    result = calculate_fee(service, biller, Decimal(100), now=now)

    assert result == Decimal("5.00")


def test_tiered_fee_not_implemented():
    service = create_service("tiered", "5.00")
    biller = create_biller()

    with pytest.raises(NotImplementedError):
        calculate_fee(service, biller, Decimal(100))


def test_tiered_fee_fixed_tier():
    tiers = [
        {"min_amount": "0", "max_amount": "100", "fee_type": "fixed", "fee_value": "5.00"},
        {"min_amount": "100.01", "max_amount": None, "fee_type": "percentage", "fee_value": "2"},
    ]
    service = create_service("tiered", None, tiers=tiers)
    biller = create_biller()

    result = calculate_fee(service, biller, Decimal("75"))

    assert result == Decimal("5.00")


def test_tiered_fee_percentage_tier():
    tiers = [
        {"min_amount": "0", "max_amount": "100", "fee_type": "fixed", "fee_value": "5.00"},
        {"min_amount": "100.01", "max_amount": None, "fee_type": "percentage", "fee_value": "2"},
    ]
    service = create_service("tiered", None, tiers=tiers)
    biller = create_biller()

    result = calculate_fee(service, biller, Decimal("200"))

    assert result == Decimal("4.00")


def test_tiered_fee_no_matching_tier():
    tiers = [
        {"min_amount": "100", "max_amount": "200", "fee_type": "fixed", "fee_value": "5.00"},
    ]
    service = create_service("tiered", None, tiers=tiers)
    biller = create_biller()

    with pytest.raises(ValueError):
        calculate_fee(service, biller, Decimal("50"))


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


def test_agent_commission_40_percent():
    assert calculate_agent_commission(Decimal("10.00")) == Decimal("4.00")


def test_agent_commission_rounding():
    assert calculate_agent_commission(Decimal("3.33")) == Decimal("1.33")


def test_agent_commission_zero_and_negative():
    assert calculate_agent_commission(Decimal("0.00")) == Decimal("0.00")
    with pytest.raises(ValueError):
        calculate_agent_commission(Decimal("-1.00"))


def test_fee_breakdown_agent_and_customer():
    service = create_service("fixed", "5.00")
    biller = create_biller()

    customer = calculate_fee_breakdown(service, biller, Decimal("100"), is_agent=False)
    agent = calculate_fee_breakdown(service, biller, Decimal("100"), is_agent=True)

    assert customer == {"fee": Decimal("5.00"), "agent_commission": Decimal("0.00")}
    assert agent == {"fee": Decimal("5.00"), "agent_commission": Decimal("2.00")}
def test_percentage_fee_negative_rejected():
    service = create_service("percentage", "-1.5")
    biller = create_biller()

    with pytest.raises(ValueError):
        calculate_fee(service, biller, Decimal("100"))
