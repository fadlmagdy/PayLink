from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.accounts.models import LedgerEntry, Wallet, WalletHold
from app.database import Base
from app.payment_processing.domain import PaymentStatus
from app.payment_processing.models import Payment
from app.payment_processing.wallet import (
    InsufficientFunds,
    SQLAlchemyWalletPort,
    WalletError,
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


def _seed_wallet(db, initial_credit: Decimal = Decimal("500.00")) -> Wallet:
    wallet = Wallet(user_id=1)
    db.add(wallet)
    db.flush()
    if initial_credit > 0:
        db.add(
            LedgerEntry(
                wallet_id=wallet.id,
                entry_type="credit",
                amount=initial_credit,
                description="Initial seed",
            )
        )
    db.commit()
    db.refresh(wallet)
    return wallet


def _seed_payment(db, *, payment_id: int, wallet_id: int, amount: Decimal) -> Payment:
    payment = Payment(
        id=payment_id,
        reference=f"PL-TEST-{payment_id}",
        customer_id=1,
        wallet_id=wallet_id,
        biller_code="electroco",
        account_reference="123456",
        amount=amount,
        currency="EGP",
        status=PaymentStatus.COMPLETED.value,
        idempotency_key=f"key-{payment_id}",
        request_fingerprint=f"fp-{payment_id}",
    )
    db.add(payment)
    db.commit()
    return payment


def test_lock_wallet_not_found(db):
    port = SQLAlchemyWalletPort(db)
    with pytest.raises(WalletError, match="Wallet not found"):
        port.hold_funds(wallet_id=999, payment_id=1, amount=Decimal("10.00"))


def test_balances_with_credits_debits_and_holds(db):
    wallet = _seed_wallet(db, initial_credit=Decimal("100.00"))
    db.add_all(
        [
            LedgerEntry(
                wallet_id=wallet.id,
                entry_type="top_up",
                amount=Decimal("50.00"),
                description="Top up",
            ),
            LedgerEntry(
                wallet_id=wallet.id,
                entry_type="deposit",
                amount=Decimal("25.00"),
                description="Deposit",
            ),
            LedgerEntry(
                wallet_id=wallet.id,
                entry_type="debit",
                amount=Decimal("20.00"),
                description="Debit",
            ),
            LedgerEntry(
                wallet_id=wallet.id,
                entry_type="payment",
                amount=Decimal("15.00"),
                description="Payment",
            ),
            WalletHold(
                wallet_id=wallet.id,
                payment_id=10,
                amount=Decimal("30.00"),
                status="held",
            ),
        ]
    )
    db.commit()

    port = SQLAlchemyWalletPort(db)
    available, held = port.balances(wallet.id)
    assert held == Decimal("30.00")
    assert available == Decimal("110.00")


def test_hold_funds_success_idempotent_and_insufficient(db):
    wallet = _seed_wallet(db, initial_credit=Decimal("200.00"))
    _seed_payment(db, payment_id=1, wallet_id=wallet.id, amount=Decimal("60.00"))
    _seed_payment(db, payment_id=2, wallet_id=wallet.id, amount=Decimal("150.00"))
    port = SQLAlchemyWalletPort(db)

    # First hold succeeds (remaining available = 140.00)
    port.hold_funds(wallet.id, payment_id=1, amount=Decimal("60.00"))
    db.commit()

    # Duplicate hold for same payment_id is a no-op
    port.hold_funds(wallet.id, payment_id=1, amount=Decimal("60.00"))
    assert db.query(WalletHold).filter_by(payment_id=1).count() == 1

    # Exceeding remaining available balance (140.00) raises InsufficientFunds
    with pytest.raises(InsufficientFunds):
        port.hold_funds(wallet.id, payment_id=2, amount=Decimal("150.00"))


def test_capture_funds_all_states(db):
    wallet = _seed_wallet(db, initial_credit=Decimal("200.00"))
    _seed_payment(db, payment_id=100, wallet_id=wallet.id, amount=Decimal("75.00"))
    _seed_payment(db, payment_id=101, wallet_id=wallet.id, amount=Decimal("25.00"))
    port = SQLAlchemyWalletPort(db)

    # Missing hold
    with pytest.raises(WalletError, match="Wallet hold not found"):
        port.capture_funds(payment_id=999)

    # Normal capture
    port.hold_funds(wallet.id, payment_id=100, amount=Decimal("75.00"))
    port.capture_funds(payment_id=100)
    db.commit()

    hold = db.query(WalletHold).filter_by(payment_id=100).one()
    assert hold.status == "captured"

    debit_entry = (
        db.query(LedgerEntry)
        .filter_by(wallet_id=wallet.id, entry_type="debit")
        .one()
    )
    assert Decimal(debit_entry.amount) == Decimal("75.00")

    # Idempotent capture when already captured
    port.capture_funds(payment_id=100)
    assert (
        db.query(LedgerEntry)
        .filter_by(wallet_id=wallet.id, entry_type="debit")
        .count()
        == 1
    )

    # Cannot capture a released hold
    port.hold_funds(wallet.id, payment_id=101, amount=Decimal("25.00"))
    port.release_funds(payment_id=101)
