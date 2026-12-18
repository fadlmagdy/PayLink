import hashlib
import json
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.biller_integration.base import BillerOutcome
from app.biller_integration.factory import BillerFactory
from app.notifications.service import NotificationService
from app.payment_processing.domain import PaymentStatus, money, transition
from app.payment_processing.fraud import (
    FraudCheckError,
    build_default_fraud_chain,
)
from app.payment_processing.models import CallbackReceipt, Payment
from app.payment_processing.wallet import InsufficientFunds, SQLAlchemyWalletPort

RETRY_INTERVALS_MINUTES = (1, 5, 15)


class PaymentError(Exception):
    pass


class IdempotencyConflict(PaymentError):
    pass


class PaymentService:
    def __init__(self, db: Session, wallet=None, adapter_factory=BillerFactory,
                 notification_service=None, fraud_chain=None):
        self.db = db
        self.wallet = wallet or SQLAlchemyWalletPort(db)
        self.adapter_factory = adapter_factory
        self.notifications = notification_service or NotificationService(db)
        self.fraud_chain = fraud_chain or build_default_fraud_chain()

    @staticmethod
    def _fingerprint(wallet_id, biller_code, account_reference, amount):
        raw = json.dumps({
            "wallet_id": wallet_id, "biller_code": biller_code.lower(),
            "account_reference": account_reference, "amount": str(amount),
        }, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode()).hexdigest()

    def create_payment(self, *, customer_id: int, wallet_id: int, biller_code: str,
                       account_reference: str, amount, idempotency_key: str,
                       recipient: str = "", verification_level: str = "basic",
                       is_blocked: bool = False) -> Payment:
        amount = money(amount)
        # Validate the biller before reserving customer funds.
        adapter = self.adapter_factory.create(biller_code)
        if not idempotency_key or len(idempotency_key) > 128:
            raise PaymentError("A valid Idempotency-Key (1-128 characters) is required")
        fingerprint = self._fingerprint(wallet_id, biller_code, account_reference, amount)
        existing = self.db.query(Payment).filter_by(
            wallet_id=wallet_id, idempotency_key=idempotency_key
        ).one_or_none()
        if existing:
            if existing.request_fingerprint != fingerprint:
                raise IdempotencyConflict("Idempotency key was already used with a different request")
            return existing

        # Run Chain of Responsibility fraud checks before holding funds.
        try:
            self.fraud_chain.handle(
                self.db,
                customer_id=customer_id,
                amount=amount,
                verification_level=verification_level,
                is_blocked=is_blocked,
            )
        except FraudCheckError as exc:
            raise PaymentError(str(exc)) from exc

        payment = Payment(
            reference=f"PL-{uuid.uuid4().hex[:20].upper()}",
            customer_id=customer_id,
            wallet_id=wallet_id,
            biller_code=biller_code.lower(),
            account_reference=account_reference,
            amount=amount,
            currency="EGP",
            status=PaymentStatus.INITIATED.value,
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
        )
        self.db.add(payment)
        try:
            self.db.flush()
            self.wallet.hold_funds(wallet_id, payment.id, amount)
            payment.status = transition(payment.status, PaymentStatus.FUNDS_HELD).value
            self.db.commit()
            self.db.refresh(payment)
        except InsufficientFunds:
            self.db.rollback()
            raise
        except IntegrityError:
            self.db.rollback()
            existing = self.db.query(Payment).filter_by(
                wallet_id=wallet_id, idempotency_key=idempotency_key
            ).one_or_none()
            if existing:
                if existing.request_fingerprint != fingerprint:
                    raise IdempotencyConflict("Idempotency key was already used with a different request")
                return existing
            raise

        payment.status = transition(payment.status, PaymentStatus.SENT_TO_BILLER).value
        self.db.commit()
        try:
            response = adapter.pay(
                account_reference=account_reference,
                amount=str(amount),
                payment_reference=payment.reference,
            )
        except Exception as exc:  # noqa: BLE001
            # Any ambiguous transport/protocol failure is Unknown: do not release funds.
            self.db.refresh(payment)
            payment.status = transition(payment.status, PaymentStatus.UNKNOWN).value
            payment.failure_reason = f"Awaiting biller confirmation: {exc}"
            self.db.commit()
            return payment

        self.db.refresh(payment)
        if response.outcome == BillerOutcome.SUCCESS:
            self._complete(payment, recipient)
        elif response.outcome == BillerOutcome.FAILED:
            self._fail(payment, response.message or "Biller rejected payment", recipient)
        else:
            payment.biller_reference = response.biller_reference
            self.db.commit()
        return payment

    def retry_unknown_payment(self, *, payment_reference: str, recipient: str = "",
                              max_attempts: int = len(RETRY_INTERVALS_MINUTES)) -> Payment:
        """Re-query an UNKNOWN payment up to 3 times (1, 5, and 15 minutes backoff)."""
        payment = self.db.query(Payment).filter_by(reference=payment_reference).one_or_none()
        if payment is None:
            raise PaymentError("Payment reference not found")
        if payment.status != PaymentStatus.UNKNOWN.value:
            return payment

        adapter = self.adapter_factory.create(payment.biller_code)
        for attempt in range(1, max_attempts + 1):
            try:
                response = adapter.pay(
                    account_reference=payment.account_reference,
                    amount=str(payment.amount),
                    payment_reference=payment.reference,
                )
            except Exception as exc:  # noqa: BLE001
                payment.failure_reason = (
                    f"Retry {attempt}/{max_attempts} failed: {exc}"
                )
                self.db.commit()
                continue

            if response.outcome == BillerOutcome.SUCCESS:
                self._complete(payment, recipient)
                return payment
            if response.outcome == BillerOutcome.FAILED:
                self._fail(
                    payment,
                    response.message or "Biller rejected payment on retry",
                    recipient,
                )
                return payment
            payment.biller_reference = response.biller_reference or payment.biller_reference
            self.db.commit()

        # Exhausted all retries: keep UNKNOWN until daily reconciliation.
        payment.failure_reason = (
            f"Exhausted {max_attempts} retries; awaiting daily reconciliation"
        )
        self.db.commit()
        return payment

    def _complete(self, payment: Payment, recipient: str = "") -> None:
        if payment.status in {PaymentStatus.COMPLETED.value, PaymentStatus.FAILED.value}:
            return
        payment.status = transition(payment.status, PaymentStatus.COMPLETED).value
        self.wallet.capture_funds(payment.id)
        self.notifications.enqueue_payment_result(payment, PaymentStatus.COMPLETED.value, recipient)
        self.db.commit()

    def _fail(self, payment: Payment, reason: str, recipient: str = "") -> None:
        if payment.status in {PaymentStatus.COMPLETED.value, PaymentStatus.FAILED.value}:
            return
        payment.status = transition(payment.status, PaymentStatus.FAILED).value
        payment.failure_reason = reason
        self.wallet.release_funds(payment.id)
        self.notifications.enqueue_payment_result(payment, PaymentStatus.FAILED.value, recipient)
        self.db.commit()

    def process_callback(self, *, biller_code: str, callback_id: str,
                         payment_reference: str, status: str, biller_reference: str | None = None,
                         recipient: str = "") -> tuple[Payment, bool]:
        payment = self.db.query(Payment).filter_by(reference=payment_reference).one_or_none()
        if payment is None:
            raise PaymentError("Payment reference not found")
        receipt = CallbackReceipt(
            biller_code=biller_code.lower(), callback_id=callback_id,
            payment_reference=payment_reference,
        )
        self.db.add(receipt)
        try:
            self.db.flush()
        except IntegrityError:
            self.db.rollback()
            existing = self.db.query(Payment).filter_by(reference=payment_reference).one()
            return existing, False

        if payment.status in {PaymentStatus.COMPLETED.value, PaymentStatus.FAILED.value}:
            self.db.commit()
            return payment, False

        payment.biller_reference = biller_reference or payment.biller_reference
        normalized = status.lower()
        if normalized in {"success", "completed"}:
            self._complete(payment, recipient)
        elif normalized in {"failed", "failure", "rejected"}:
            self._fail(payment, "TopUpNet reported payment failure", recipient)
        else:
            self.db.commit()
            raise PaymentError("Callback status must be success or failed")
        return payment, True
