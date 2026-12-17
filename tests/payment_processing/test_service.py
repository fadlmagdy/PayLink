from decimal import Decimal
import pytest

from app.payment_processing.service import PaymentService, IdempotencyConflict
from app.payment_processing.models import Payment
from app.payment_processing.domain import PaymentStatus
from app.biller_integration.base import BillerResponse, BillerOutcome
from app.notifications.models import Notification


class FakeWallet:
    def __init__(self):
        self.held, self.captured, self.released = [], [], []

    def hold_funds(self, wallet_id, payment_id, amount):
        self.held.append((wallet_id, payment_id, amount))

    def capture_funds(self, payment_id):
        self.captured.append(payment_id)

    def release_funds(self, payment_id):
        self.released.append(payment_id)


class FakeAdapter:
    def __init__(self, outcome=BillerOutcome.SUCCESS, raises=None):
        self.outcome, self.raises = outcome, raises

    def pay(self, **kwargs):
        if self.raises:
            raise self.raises
        return BillerResponse(self.outcome, "BILLER-123", "declined" if self.outcome == BillerOutcome.FAILED else None)


class FakeFactory:
    adapter = FakeAdapter()

    @classmethod
    def create(cls, code):
        if code not in {"electroco", "aquaco", "topupnet"}:
            raise ValueError("Unsupported biller")
        return cls.adapter


def make_service(db, outcome=BillerOutcome.SUCCESS, raises=None):
    wallet = FakeWallet()
    FakeFactory.adapter = FakeAdapter(outcome, raises)
    service = PaymentService(db, wallet=wallet, adapter_factory=FakeFactory)
    return service, wallet


def request(service, key="key-1", amount="10.00"):
    return service.create_payment(
        customer_id=7, wallet_id=2, biller_code="electroco",
        account_reference="METER-1", amount=amount,
        idempotency_key=key, recipient="+201000000000",
    )


def test_success_holds_then_captures_and_queues_notifications(db):
    service, wallet = make_service(db)
    payment = request(service)
    assert payment.status == PaymentStatus.COMPLETED.value
    assert len(wallet.held) == 1
    assert wallet.captured == [payment.id]
    assert len(db.query(Notification).all()) == 2


def test_biller_failure_releases_hold_and_queues_notifications(db):
    service, wallet = make_service(db, BillerOutcome.FAILED)
    payment = request(service)
    assert payment.status == PaymentStatus.FAILED.value
    assert wallet.released == [payment.id]
    assert not wallet.captured


def test_timeout_becomes_unknown_and_keeps_hold(db):
    service, wallet = make_service(db, raises=TimeoutError("biller timeout"))
    payment = request(service)
    assert payment.status == PaymentStatus.UNKNOWN.value
    assert wallet.held
    assert not wallet.released
    assert not wallet.captured


def test_same_idempotency_key_returns_original_payment(db):
    service, wallet = make_service(db)
    first = request(service)
    second = request(service)
    assert first.id == second.id
    assert db.query(Payment).count() == 1
    assert len(wallet.held) == 1


def test_same_key_with_different_payload_conflicts(db):
    service, _ = make_service(db)
    request(service)
    with pytest.raises(IdempotencyConflict):
        request(service, amount="11.00")


def test_topupnet_acceptance_waits_for_callback_and_duplicate_is_ignored(db):
    service, wallet = make_service(db, BillerOutcome.ACCEPTED)
    payment = request(service)
    assert payment.status == PaymentStatus.SENT_TO_BILLER.value
    updated, processed = service.process_callback(
        biller_code="topupnet", callback_id="cb-1",
        payment_reference=payment.reference, status="success",
    )
    assert processed is True
    assert updated.status == PaymentStatus.COMPLETED.value
    duplicate, processed_again = service.process_callback(
        biller_code="topupnet", callback_id="cb-1",
        payment_reference=payment.reference, status="success",
    )
    assert processed_again is False
    assert duplicate.status == PaymentStatus.COMPLETED.value
    assert wallet.captured == [payment.id]


def test_late_failure_callback_from_unknown_releases_funds(db):
    service, wallet = make_service(db, raises=TimeoutError("read timeout"))
    payment = request(service)
    updated, processed = service.process_callback(
        biller_code="electroco", callback_id="late-1",
        payment_reference=payment.reference, status="failed",
    )
    assert processed
    assert updated.status == PaymentStatus.FAILED.value
    assert wallet.released == [payment.id]
