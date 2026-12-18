from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from app.billers.models import Biller, BillerService

AGENT_COMMISSION_RATE = Decimal("0.40")


def round_fee(fee: Decimal) -> Decimal:
    return fee.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def calculate_fee(
    service: BillerService,
    biller: Biller,
    amount: Decimal,
) -> Decimal:

    if amount <= 0:
        raise ValueError("Bill amount must be greater than zero")

    if service.min_amount is not None and amount < service.min_amount:
        raise ValueError("Bill amount is below the minimum limit")

    if service.max_amount is not None and amount > service.max_amount:
        raise ValueError("Bill amount exceeds the maximum limit")

    # Check active promotion
    now = datetime.now(UTC)

    if (
        biller.promo_start_at is not None
        and biller.promo_end_at is not None
        and biller.promo_start_at <= now <= biller.promo_end_at
    ):
        return Decimal("0.00")

    # Calculate fee
    fee_type = service.fee_type.lower()

    if fee_type == "fixed":
        return round_fee(service.fee_value)

    elif fee_type == "percentage":
        fee = amount * service.fee_value / Decimal(100)
        return round_fee(fee)

    elif fee_type == "tiered":
        raise NotImplementedError(
            "Tiered fee calculation requires the tier configuration"
        )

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
