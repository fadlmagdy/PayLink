"""add minimum fee to biller services

Revision ID: 768fef0537f0
Revises: 3d2bc55e954c
Create Date: 2026-12-18 20:16:05.409231

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '768fef0537f0'
down_revision: Union[str, Sequence[str], None] = '3d2bc55e954c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "biller_services",
        sa.Column(
            "minimum_fee",
            sa.Numeric(12, 2),
            nullable=False,
            server_default="0.00",
            ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("biller_services", "minimum_fee")
