from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy.orm import Session

from app.payment_processing.domain import PaymentStatus, money
from app.payment_processing.models import Payment


@dataclass
class SettlementRecord:
    payment_reference: str
    amount: Decimal
    status: str = "completed"


@dataclass
class ReconciliationDiscrepancy:
    payment_reference: str
    reason: str
    paylink_status: str | None = None
    paylink_amount: str | None = None
    biller_status: str | None = None
    biller_amount: str | None = None


@dataclass
class ReconciliationReport:
    biller_code: str
    matched_count: int = 0
    discrepancies: list[ReconciliationDiscrepancy] = field(default_factory=list)


def reconcile_settlement(
    db: Session,
    *,
    biller_code: str,
    settlement_records: list[SettlementRecord],
) -> ReconciliationReport:
    """Compare PayLink payments against a biller's daily settlement file."""
    normalized_biller = biller_code.lower()
    report = ReconciliationReport(biller_code=normalized_biller)

    payments = (
        db.query(Payment)
        .filter(Payment.biller_code == normalized_biller)
        .all()
    )
    by_reference = {p.reference: p for p in payments}
    seen_references: set[str] = set()

    for record in settlement_records:
        seen_references.add(record.payment_reference)
        record_amount = money(record.amount)
        payment = by_reference.get(record.payment_reference)

        if payment is None:
            report.discrepancies.append(
                ReconciliationDiscrepancy(
                    payment_reference=record.payment_reference,
                    reason="missing_in_paylink",
                    biller_status=record.status,
                    biller_amount=str(record_amount),
                )
            )
            continue

        payment_amount = money(payment.amount)
        if payment_amount != record_amount:
            report.discrepancies.append(
                ReconciliationDiscrepancy(
                    payment_reference=record.payment_reference,
                    reason="amount_mismatch",
                    paylink_status=payment.status,
                    paylink_amount=str(payment_amount),
                    biller_status=record.status,
                    biller_amount=str(record_amount),
                )
            )
            continue

        if payment.status != PaymentStatus.COMPLETED.value:
            report.discrepancies.append(
                ReconciliationDiscrepancy(
                    payment_reference=record.payment_reference,
                    reason="status_mismatch",
                    paylink_status=payment.status,
                    paylink_amount=str(payment_amount),
                    biller_status=record.status,
                    biller_amount=str(record_amount),
                )
            )
            continue

        report.matched_count += 1

    for reference, payment in by_reference.items():
        if (
            reference not in seen_references
            and payment.status == PaymentStatus.COMPLETED.value
        ):
            report.discrepancies.append(
                ReconciliationDiscrepancy(
                    payment_reference=reference,
                    reason="missing_in_biller",
                    paylink_status=payment.status,
                    paylink_amount=str(money(payment.amount)),
                )
            )

    return report
