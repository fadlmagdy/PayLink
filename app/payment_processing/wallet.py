
from decimal import Decimal
from typing import ClassVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts.models import LedgerEntry, Wallet, WalletHold
from app.audit.models import AuditLog
from app.payment_processing.models import Payment


class WalletError(Exception):
    pass


class InsufficientFunds(WalletError):
    pass


class SQLAlchemyWalletPort:
    CREDIT_TYPES: ClassVar[set[str]] = {"credit", "top_up", "deposit"}
    DEBIT_TYPES: ClassVar[set[str]] = {"debit", "payment"}

    def __init__(self, db: Session):
        self.db = db

    def _lock_wallet(self, wallet_id: int) -> Wallet:
        wallet = self.db.execute(
            select(Wallet).where(Wallet.id == wallet_id).with_for_update()
        ).scalar_one_or_none()

        if wallet is None:
            raise WalletError("Wallet not found")

        return wallet

    def balances(self, wallet_id: int) -> tuple[Decimal, Decimal]:
        entries = self.db.query(LedgerEntry).filter_by(
            wallet_id=wallet_id
        ).all()

        credits = sum(
            (
                Decimal(e.amount)
                for e in entries
                if e.entry_type.lower() in self.CREDIT_TYPES
            ),
            Decimal("0.00"),
        )

        debits = sum(
            (
                Decimal(e.amount)
                for e in entries
                if e.entry_type.lower() in self.DEBIT_TYPES
            ),
            Decimal("0.00"),
        )

        held = self.db.query(
            func.coalesce(func.sum(WalletHold.amount), 0)
        ).filter(
            WalletHold.wallet_id == wallet_id,
            WalletHold.status == "held",
        ).scalar()

        held = Decimal(str(held or "0.00"))

        return credits - debits - held, held

    def hold_funds(
        self,
        wallet_id: int,
        payment_id: int,
        amount: Decimal,
    ) -> None:
        wallet = self._lock_wallet(wallet_id)

        available, _ = self.balances(wallet_id)

        if available < amount:
            raise InsufficientFunds(
                "Insufficient available wallet balance"
            )

        existing = self.db.query(WalletHold).filter_by(
            payment_id=payment_id
        ).one_or_none()

        if existing:
            return

        payment = self.db.query(Payment).filter_by(
            id=payment_id
        ).one_or_none()

        if payment is None:
            raise WalletError("Payment not found")

        hold = WalletHold(
            wallet_id=wallet_id,
            payment_id=payment_id,
            amount=amount,
            status="held",
        )

        self.db.add(hold)
        self.db.flush()

        self.db.add(
            AuditLog(
                action="wallet.hold",
                actor_type="customer",
                actor_id=payment.customer_id,
                wallet_id=wallet_id,
                payment_id=payment_id,
                amount=amount,
                currency=wallet.currency,
                reason=f"Funds held for payment {payment_id}",
            )
        )

    def capture_funds(self, payment_id: int) -> None:
        hold = self.db.query(WalletHold).filter_by(
            payment_id=payment_id
        ).with_for_update().one_or_none()

        if hold is None:
            raise WalletError("Wallet hold not found")

        if hold.status == "captured":
            return

        if hold.status != "held":
            raise WalletError(
                f"Cannot capture a hold in state {hold.status}"
            )

        payment = self.db.query(Payment).filter_by(
            id=payment_id
        ).one_or_none()

        if payment is None:
            raise WalletError("Payment not found")

        hold.status = "captured"

        ledger_entry = LedgerEntry(
            wallet_id=hold.wallet_id,
            entry_type="debit",
            amount=hold.amount,
            description=f"Payment {payment_id} captured",
        )

        self.db.add(ledger_entry)
        self.db.flush()

        wallet = self._lock_wallet(hold.wallet_id)

        self.db.add(
            AuditLog(
                action="wallet.capture",
                actor_type="customer",
                actor_id=payment.customer_id,
                wallet_id=hold.wallet_id,
                payment_id=payment_id,
                ledger_entry_id=ledger_entry.id,
                amount=hold.amount,
                currency=wallet.currency,
                reason=f"Funds captured for payment {payment_id}",
            )
        )

    def release_funds(self, payment_id: int) -> None:
        hold = self.db.query(WalletHold).filter_by(
            payment_id=payment_id
        ).with_for_update().one_or_none()

        if hold is None or hold.status == "released":
            return

        if hold.status != "held":
            raise WalletError(
                f"Cannot release a hold in state {hold.status}"
            )

        payment = self.db.query(Payment).filter_by(
            id=payment_id
        ).one_or_none()

        if payment is None:
            raise WalletError("Payment not found")

        wallet = self._lock_wallet(hold.wallet_id)

        hold.status = "released"

        self.db.add(
            AuditLog(
                action="wallet.release",
                actor_type="customer",
                actor_id=payment.customer_id,
                wallet_id=hold.wallet_id,
                payment_id=payment_id,
                amount=hold.amount,
                currency=wallet.currency,
                reason=f"Funds released for failed payment {payment_id}",
            )
        )


class WalletPort:
    def hold_funds(self, wallet_id: int, payment_id: int, amount: Decimal) -> None:
        ...

    def capture_funds(self, payment_id: int) -> None:
        ...

    def release_funds(self, payment_id: int) -> None:
        ...
