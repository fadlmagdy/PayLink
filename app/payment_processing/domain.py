from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from enum import StrEnum


class PaymentStatus(StrEnum):
    INITIATED = "Initiated"
    FUNDS_HELD = "FundsHeld"
    SENT_TO_BILLER = "SentToBiller"
    COMPLETED = "Completed"
    FAILED = "Failed"
    REJECTED = "Rejected"
    UNKNOWN = "Unknown"


FINAL_STATUSES = {PaymentStatus.COMPLETED, PaymentStatus.FAILED, PaymentStatus.REJECTED}

_ALLOWED = {
    PaymentStatus.INITIATED: {PaymentStatus.FUNDS_HELD, PaymentStatus.REJECTED},
    PaymentStatus.FUNDS_HELD: {PaymentStatus.SENT_TO_BILLER, PaymentStatus.FAILED},
    PaymentStatus.SENT_TO_BILLER: {
        PaymentStatus.COMPLETED, PaymentStatus.FAILED, PaymentStatus.UNKNOWN
    },
    PaymentStatus.UNKNOWN: {PaymentStatus.COMPLETED, PaymentStatus.FAILED},
    PaymentStatus.COMPLETED: set(),
    PaymentStatus.FAILED: set(),
    PaymentStatus.REJECTED: set(),
}


def transition(current: PaymentStatus | str, target: PaymentStatus | str) -> PaymentStatus:
    current, target = PaymentStatus(current), PaymentStatus(target)
    if target not in _ALLOWED[current]:
        raise ValueError(f"Invalid payment transition: {current.value} -> {target.value}")
    return target


def money(value: Decimal | str | int) -> Decimal:
    try:
        raw = Decimal(str(value))
        if not raw.is_finite() or raw <= 0:
            raise ValueError("Amount must be a positive finite decimal")
        amount = raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("Amount must be a positive finite decimal") from exc
    if amount <= 0:
        raise ValueError("Amount must be a positive finite decimal")
    return amount
