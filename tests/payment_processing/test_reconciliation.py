from decimal import Decimal

from app.payment_processing.domain import PaymentStatus
from app.payment_processing.models import Payment
from app.payment_processing.reconciliation import (
    SettlementRecord,
    reconcile_settlement,
)


def _add_payment(db, *, ref: str, biller: str, amount: Decimal, status: str):
    payment = Payment(
        reference=ref,
        customer_id=1,
        wallet_id=1,
        biller_code=biller,
        account_reference="123456",
        amount=amount,
        currency="EGP",
        status=status,
        idempotency_key=f"key-{ref}",
        request_fingerprint=f"fp-{ref}",
    )
    db.add(payment)
    db.commit()
    return payment


def test_reconcile_settlement_all_cases(db_session):
    _add_payment(
        db_session,
        ref="PL-MATCH",
        biller="electroco",
        amount=Decimal("100.00"),
        status=PaymentStatus.COMPLETED.value,
    )
    _add_payment(
        db_session,
        ref="PL-STATUS-MISMATCH",
        biller="electroco",
        amount=Decimal("200.00"),
        status=PaymentStatus.FAILED.value,
    )
    _add_payment(
        db_session,
        ref="PL-AMOUNT-MISMATCH",
        biller="electroco",
        amount=Decimal("150.00"),
        status=PaymentStatus.COMPLETED.value,
    )
    _add_payment(
        db_session,
        ref="PL-ONLY-PAYLINK",
        biller="electroco",
        amount=Decimal("50.00"),
        status=PaymentStatus.COMPLETED.value,
    )

    records = [
        SettlementRecord(payment_reference="PL-MATCH", amount=Decimal("100.00")),
        SettlementRecord(
            payment_reference="PL-STATUS-MISMATCH", amount=Decimal("200.00")
        ),
        SettlementRecord(
            payment_reference="PL-AMOUNT-MISMATCH", amount=Decimal("175.00")
        ),
        SettlementRecord(
            payment_reference="PL-ONLY-BILLER", amount=Decimal("80.00")
        ),
    ]

    report = reconcile_settlement(
        db_session, biller_code="electroco", settlement_records=records
    )

    assert report.matched_count == 1
    reasons = {d.payment_reference: d.reason for d in report.discrepancies}
    assert reasons == {
        "PL-STATUS-MISMATCH": "status_mismatch",
        "PL-AMOUNT-MISMATCH": "amount_mismatch",
        "PL-ONLY-BILLER": "missing_in_paylink",
        "PL-ONLY-PAYLINK": "missing_in_biller",
    }
