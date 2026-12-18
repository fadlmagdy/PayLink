from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.billers.models import Biller, BillerService

AGENT_COMMISSION_RATE = Decimal("0.40")
TWO_PLACES = Decimal("0.01")
HUNDRED = Decimal(100)
ZERO = Decimal("0.00")


def round_fee(fee: Decimal) -> Decimal:
    return fee.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def is_promotion_active(biller: Biller, now: datetime | None = None) -> bool:
    current_time = now if now is not None else datetime.now(UTC)
    if biller.promo_start_at is None or biller.promo_end_at is None:
        return False
    return biller.promo_start_at <= current_time <= biller.promo_end_at


def _validate_fee_value(fee_value: Decimal | None, label: str) -> Decimal:
    if fee_value is None:
        raise ValueError(f"{label} fee value is required")
    value = Decimal(str(fee_value))
    if value < 0:
        raise ValueError(f"{label} fee value cannot be negative")
    return value


def _calculate_fixed_fee(service: BillerService) -> Decimal:
    value = _validate_fee_value(service.fee_value, "Fixed")
    return round_fee(value)


def _calculate_percentage_fee(service: BillerService, amount: Decimal) -> Decimal:
    rate = _validate_fee_value(service.fee_value, "Percentage")
    return round_fee((amount * rate) / HUNDRED)


def _extract_tier_attr(tier: Any, key: str, default: Any = None) -> Any:
    if isinstance(tier, Mapping):
        return tier.get(key, default)
    return getattr(tier, key, default)


def _calculate_tiered_fee(
    service: BillerService,
    amount: Decimal,
    tiers: Iterable[Any] | None = None,
) -> Decimal:
    configured_tiers = tiers if tiers is not None else getattr(service, "tiers", None)
    if not configured_tiers:
        raise NotImplementedError(
            "Tiered fee calculation requires the tier configuration"
        )

    normalized_tiers: list[tuple[Decimal, Decimal | None, str, Decimal]] = []
    for tier in configured_tiers:
        min_amt = Decimal(str(_extract_tier_attr(tier, "min_amount", "0")))
        max_raw = _extract_tier_attr(tier, "max_amount", None)
        max_amt = Decimal(str(max_raw)) if max_raw is not None else None
        fee_type = str(_extract_tier_attr(tier, "fee_type", "fixed")).lower()
        fee_value = Decimal(str(_extract_tier_attr(tier, "fee_value", "0")))

        if min_amt < 0 or (max_amt is not None and max_amt < min_amt):
            raise ValueError("Invalid tier amount range")
        if fee_value < 0:
            raise ValueError("Tier fee value cannot be negative")

        normalized_tiers.append((min_amt, max_amt, fee_type, fee_value))

    normalized_tiers.sort(key=lambda item: item[0])

    for min_amt, max_amt, fee_type, fee_value in normalized_tiers:
        in_lower = amount >= min_amt
        in_upper = max_amt is None or amount <= max_amt
        if in_lower and in_upper:
            if fee_type == "fixed":
                return round_fee(fee_value)
            if fee_type == "percentage":
                return round_fee((amount * fee_value) / HUNDRED)
            raise ValueError("Invalid tier fee type")

    raise ValueError("No matching fee tier found for amount")


def _apply_minimum_fee(service: BillerService, fee: Decimal) -> Decimal:
    raw_min_fee = getattr(service, "minimum_fee", None)
    if raw_min_fee is None:
        return round_fee(fee)

    min_fee = Decimal(str(raw_min_fee))
    if min_fee < 0:
        raise ValueError("Minimum fee cannot be negative")

    return max(round_fee(fee), round_fee(min_fee))


def calculate_fee(
    service: BillerService,
    biller: Biller,
    amount: Decimal,
    *,
    now: datetime | None = None,
    tiers: Iterable[Any] | None = None,
) -> Decimal:
    amount_dec = Decimal(str(amount))

    if amount_dec <= 0:
        raise ValueError("Bill amount must be greater than zero")

    if service.min_amount is not None and amount_dec < Decimal(str(service.min_amount)):
        raise ValueError("Bill amount is below the minimum limit")

    if service.max_amount is not None and amount_dec > Decimal(str(service.max_amount)):
        raise ValueError("Bill amount exceeds the maximum limit")

    # Promotions: full fee waiver while active
    if is_promotion_active(biller, now=now):
        return ZERO

    fee_type = (service.fee_type or "").lower()

    if fee_type == "fixed":
        fee = _calculate_fixed_fee(service)
    elif fee_type == "percentage":
        fee = _calculate_percentage_fee(service, amount_dec)
    elif fee_type == "tiered":
        fee = _calculate_tiered_fee(service, amount_dec, tiers=tiers)
    else:
        raise ValueError("Invalid fee type")


def calculate_agent_commission(fee: Decimal) -> Decimal:
    if fee < 0:
        raise ValueError("Fee cannot be negative")

    if fee == 0:
        return Decimal("0.00")

    return round_fee(fee * AGENT_COMMISSION_RATE)


def calculate_fee_breakdown(
    service: BillerService,
    biller: Biller,
    amount: Decimal,
    is_agent: bool = False,
) -> dict[str, Decimal]:
    fee = calculate_fee(service, biller, amount)
    commission = calculate_agent_commission(fee) if is_agent else Decimal("0.00")

    return {
        "fee": fee,
        "agent_commission": commission,
    }
    return _apply_minimum_fee(service, fee)
