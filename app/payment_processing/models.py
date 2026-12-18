from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.sql import func

from app.database import Base


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        UniqueConstraint("wallet_id", "idempotency_key", name="uq_payment_wallet_idempotency"),
    )

    id = Column(Integer, primary_key=True, index=True)
    reference = Column(String(40), unique=True, nullable=False, index=True)
    customer_id = Column(Integer, nullable=False, index=True)
    wallet_id = Column(Integer, ForeignKey("wallets.id"), nullable=False, index=True)
    biller_code = Column(String(30), nullable=False, index=True)
    account_reference = Column(String(100), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(3), nullable=False, default="EGP")
    status = Column(String(30), nullable=False, default="Initiated", index=True)
    idempotency_key = Column(String(128), nullable=False)
    request_fingerprint = Column(String(64), nullable=False)
    biller_reference = Column(String(100), nullable=True)
    failure_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class CallbackReceipt(Base):
    __tablename__ = "payment_callback_receipts"

    id = Column(Integer, primary_key=True)
    biller_code = Column(String(30), nullable=False)
    callback_id = Column(String(128), nullable=False)
    payment_reference = Column(String(40), nullable=False, index=True)
    received_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (
        UniqueConstraint("biller_code", "callback_id", name="uq_biller_callback"),
    )
