from abc import ABC, abstractmethod
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.payment_processing.domain import PaymentStatus
from app.payment_processing.models import Payment


class FraudCheckError(Exception):
    pass


class FraudRule(ABC):
    """Chain of Responsibility base class for fraud checks."""

    def __init__(self, next_rule: "FraudRule | None" = None):
        self._next = next_rule

    def handle(
        self,
        db: Session,
        *,
        customer_id: int,
        amount: Decimal,
        verification_level: str = "basic",
        is_blocked: bool = False,
    ) -> None:
        self.check(
            db,
            customer_id=customer_id,
            amount=amount,
            verification_level=verification_level,
            is_blocked=is_blocked,
        )
        if self._next is not None:
            self._next.handle(
                db,
                customer_id=customer_id,
                amount=amount,
                verification_level=verification_level,
                is_blocked=is_blocked,
            )

    @abstractmethod
    def check(
        self,
        db: Session,
        *,
        customer_id: int,
        amount: Decimal,
        verification_level: str,
        is_blocked: bool,
    ) -> None: ...


class BlockedAccountRule(FraudRule):
    def check(self, db: Session, *, customer_id: int, amount: Decimal,
              verification_level: str, is_blocked: bool) -> None:
        if is_blocked:
            raise FraudCheckError("Account is blocked")


class SinglePaymentLimitRule(FraudRule):
    def __init__(
        self,
        min_amount: Decimal = Decimal("5.00"),
        max_amount: Decimal = Decimal("10000.00"),
        next_rule: FraudRule | None = None,
    ):
        super().__init__(next_rule)
        self.min_amount = min_amount
        self.max_amount = max_amount

    def check(self, db: Session, *, customer_id: int, amount: Decimal,
              verification_level: str, is_blocked: bool) -> None:
        if amount < self.min_amount or amount > self.max_amount:
            raise FraudCheckError(
                f"Amount must be between {self.min_amount} and {self.max_amount} EGP"
            )


class DailyLimitRule(FraudRule):
    def __init__(
        self,
        basic_limit: Decimal = Decimal("5000.00"),
        verified_limit: Decimal = Decimal("30000.00"),
        next_rule: FraudRule | None = None,
    ):
        super().__init__(next_rule)
        self.basic_limit = basic_limit
        self.verified_limit = verified_limit

    def check(self, db: Session, *, customer_id: int, amount: Decimal,
              verification_level: str, is_blocked: bool) -> None:
        limit = (
            self.verified_limit
            if verification_level.lower() == "verified"
            else self.basic_limit
        )
        since = datetime.now(UTC) - timedelta(days=1)
        spent = (
            db.query(func.coalesce(func.sum(Payment.amount), 0))
            .filter(
                Payment.customer_id == customer_id,
                Payment.created_at >= since,
                Payment.status.in_([
                    PaymentStatus.FUNDS_HELD.value,
                    PaymentStatus.SENT_TO_BILLER.value,
                    PaymentStatus.UNKNOWN.value,
                    PaymentStatus.COMPLETED.value,
                ]),
            )
            .scalar()
        )
        total = Decimal(str(spent or "0.00")) + amount
        if total > limit:
            raise FraudCheckError(f"Daily payment limit of {limit} EGP exceeded")


class VelocityRule(FraudRule):
    def __init__(
        self,
        max_payments: int = 5,
        window_seconds: int = 60,
        next_rule: FraudRule | None = None,
    ):
        super().__init__(next_rule)
        self.max_payments = max_payments
        self.window_seconds = window_seconds

    def check(self, db: Session, *, customer_id: int, amount: Decimal,
              verification_level: str, is_blocked: bool) -> None:
        since = datetime.now(UTC) - timedelta(seconds=self.window_seconds)
        count = (
            db.query(func.count(Payment.id))
            .filter(
                Payment.customer_id == customer_id,
                Payment.created_at >= since,
            )
            .scalar()
        ) or 0
        if count >= self.max_payments:
            raise FraudCheckError(
                "Too many payments in a short period. Account temporarily blocked for 10 minutes"
            )


def build_default_fraud_chain() -> FraudRule:
    return BlockedAccountRule(
        SinglePaymentLimitRule(
            next_rule=DailyLimitRule(
                next_rule=VelocityRule()
            )
        )
    )
