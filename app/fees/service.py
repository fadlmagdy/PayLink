
from datetime import datetime, timezone
from decimal import Decimal

from app.billers.models import Biller, BillerService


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
    now = datetime.now(timezone.utc)

    if (
        biller.promo_start_at is not None
        and biller.promo_end_at is not None
        and biller.promo_start_at <= now <= biller.promo_end_at
    ):
        return Decimal("0.00")

    # Calculate fee
    fee_type = service.fee_type.lower()

    if fee_type == "fixed":
        return service.fee_value

    elif fee_type == "percentage":
        return amount * service.fee_value / Decimal("100")

    elif fee_type == "tiered":
        raise NotImplementedError(
            "Tiered fee calculation requires the tier configuration"
        )

    else:
        raise ValueError("Invalid fee type")
