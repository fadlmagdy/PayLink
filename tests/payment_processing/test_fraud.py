from decimal import Decimal

import pytest

from app.payment_processing.domain import PaymentStatus
from app.payment_processing.fraud import (
    BlockedAccountRule,
    DailyLimitRule,
    FraudCheckError,
    SinglePaymentLimitRule,
    VelocityRule,
    build_default_fraud_chain,
)
from app.payment_processing.models import Payment


def _add_payment(db, *, customer_id: int, amount: Decimal, ref: str, status: str):
    payment = Payment(
        reference=ref,
        customer_id=customer_id,
        wallet_id=1,
        biller_code="electroco",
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


def test_blocked_account_is_rejected(db_session):
    rule = BlockedAccountRule()
    with pytest.raises(FraudCheckError, match="blocked"):
        rule.handle(
            db_session,
            customer_id=1,
            amount=Decimal("100.00"),
            is_blocked=True,
        )


def test_single_payment_limits(db_session):
    rule = SinglePaymentLimitRule()
    with pytest.raises(FraudCheckError):
        rule.handle(db_session, customer_id=1, amount=Decimal("4.99"))
    with pytest.raises(FraudCheckError):
        rule.handle(db_session, customer_id=1, amount=Decimal("10000.01"))
    # Valid boundary amounts should pass.
    rule.handle(db_session, customer_id=1, amount=Decimal("5.00"))
    rule.handle(db_session, customer_id=1, amount=Decimal("10000.00"))


def test_daily_limit_basic_and_verified(db_session):
    _add_payment(
        db_session,
        customer_id=10,
        amount=Decimal("4500.00"),
        ref="PL-DAILY-1",
        status=PaymentStatus.COMPLETED.value,
    )
    rule = DailyLimitRule()
    with pytest.raises(FraudCheckError, match="5000.00"):
        rule.handle(
            db_session,
            customer_id=10,
            amount=Decimal("600.00"),
            verification_level="basic",
        )
    # Verified account has a 30,000 EGP limit, so it passes.
    rule.handle(
        db_session,
        customer_id=10,
        amount=Decimal("600.00"),
        verification_level="verified",
    )


def test_velocity_rule_blocks_after_five_payments(db_session):
    for i in range(5):
        _add_payment(
            db_session,
            customer_id=20,
            amount=Decimal("50.00"),
            ref=f"PL-VEL-{i}",
            status=PaymentStatus.COMPLETED.value,
        )
    rule = VelocityRule()
    with pytest.raises(FraudCheckError, match="Too many payments"):
        rule.handle(db_session, customer_id=20, amount=Decimal("50.00"))


def test_default_fraud_chain_passes_valid_payment(db_session):
    chain = build_default_fraud_chain()
    chain.handle(
        db_session,
        customer_id=30,
        amount=Decimal("250.00"),
        verification_level="basic",
        is_blocked=False,
    )
