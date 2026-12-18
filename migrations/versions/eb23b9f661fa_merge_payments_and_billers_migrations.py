"""merge payments and billers migrations

Revision ID: eb23b9f661fa
Revises: 9f12a4b8c621, b161dffbe896
Create Date: 2026-12-18 12:24:26.042566

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'eb23b9f661fa'
down_revision: Union[str, Sequence[str], None] = ('9f12a4b8c621', 'b161dffbe896')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
