"""Add payment processing, callbacks and notification outbox.

Revision ID: 9f12a4b8c621
Revises: 32679e8f5d82
"""
from alembic import op
import sqlalchemy as sa

revision = "9f12a4b8c621"
down_revision = "32679e8f5d82"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("reference", sa.String(40), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("wallet_id", sa.Integer(), sa.ForeignKey("wallets.id"), nullable=False),
        sa.Column("biller_code", sa.String(30), nullable=False),
        sa.Column("account_reference", sa.String(100), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="EGP"),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("idempotency_key", sa.String(128), nullable=False),
        sa.Column("request_fingerprint", sa.String(64), nullable=False),
        sa.Column("biller_reference", sa.String(100), nullable=True),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("wallet_id", "idempotency_key", name="uq_payment_wallet_idempotency"),
        sa.UniqueConstraint("reference"),
    )
    op.create_index("ix_payments_reference", "payments", ["reference"])
    op.create_index("ix_payments_wallet_id", "payments", ["wallet_id"])
    op.create_index("ix_payments_customer_id", "payments", ["customer_id"])
    op.create_index("ix_payments_biller_code", "payments", ["biller_code"])
    op.create_index("ix_payments_status", "payments", ["status"])

    op.create_table(
        "payment_callback_receipts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("biller_code", sa.String(30), nullable=False),
        sa.Column("callback_id", sa.String(128), nullable=False),
        sa.Column("payment_reference", sa.String(40), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("biller_code", "callback_id", name="uq_biller_callback"),
    )
    op.create_index("ix_payment_callback_receipts_payment_reference", "payment_callback_receipts", ["payment_reference"])

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("payment_reference", sa.String(40), nullable=False),
        sa.Column("recipient", sa.String(255), nullable=False),
        sa.Column("channel", sa.String(20), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_notifications_payment_reference", "notifications", ["payment_reference"])
    op.create_index("ix_notifications_status", "notifications", ["status"])


def downgrade() -> None:
    op.drop_index("ix_notifications_status", table_name="notifications")
    op.drop_index("ix_notifications_payment_reference", table_name="notifications")
    op.drop_table("notifications")
    op.drop_index("ix_payment_callback_receipts_payment_reference", table_name="payment_callback_receipts")
    op.drop_table("payment_callback_receipts")
    for name in ("ix_payments_status", "ix_payments_biller_code", "ix_payments_customer_id",
                 "ix_payments_wallet_id", "ix_payments_reference"):
        op.drop_index(name, table_name="payments")
    op.drop_table("payments")
