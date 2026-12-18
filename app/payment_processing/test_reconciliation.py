from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.payment_processing.domain import PaymentStatus
from app.payment_processing.models import Payment
from app.payment_processing.reconciliation import (
    SettlementRecord,
    reconcile_settlement,
)


@pytest.fixture()
def db():
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=engine
    )
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


def _add_payment(
    db,
    *,
    ref: str,
    biller: str,
    amount: Decimal,
    status: str,
    customer_id: int = 1,
) -> Payment:
    payment = Payment(
        reference=ref,
        customer_id=customer_id,
        biller_code=biller,
        amount=amount,
        status=status,
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


def test_reconcile_settlement_all_cases(db):
    _add_payment(
        db,
        ref="PL-MATCH",
        biller="electroco",
        amount=Decimal("100.00"),
        status=PaymentStatus.COMPLETED.value,
    )
    _add_payment(
        db,
        ref="PL-AMOUNT",
        biller="electroco",
        amount=Decimal("200.00"),
        status=PaymentStatus.COMPLETED.value,
    )
    _add_payment(
        db,
        ref="PL-STATUS",
        biller="electroco",
        amount=Decimal("150.00"),
        status=PaymentStatus.PENDING.value,
    )
    _add_payment(
        db,
        ref="PL-ONLY-PAYLINK",
        biller="electroco",
        amount=Decimal("75.00"),
        status=PaymentStatus.COMPLETED.value,
    )

    records = [
        SettlementRecord(payment_reference="PL-MATCH", amount=Decimal("100.00")),
        SettlementRecord(payment_reference="PL-AMOUNT", amount=Decimal("250.00")),
        SettlementRecord(payment_reference="PL-STATUS", amount=Decimal("150.00")),
        SettlementRecord(
            payment_reference="PL-ONLY-BILLER", amount=Decimal("50.00")
        ),
    ]

    report = reconcile_settlement(
        db,
        biller_code="ElectroCo",
        settlement_records=records,
    )

    assert report.biller_code == "electroco"
    assert report.matched_count == 1

    by_ref = {d.payment_reference: d.reason for d in report.discrepancies}
    assert by_ref == {
        "PL-AMOUNT": "amount_mismatch",
        "PL-STATUS": "status_mismatch",
        "PL-ONLY-BILLER": "missing_in_paylink",
        "PL-ONLY-PAYLINK": "missing_in_biller",
    }
