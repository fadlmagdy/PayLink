"""merge audit and biller migration heads

Revision ID: 3d2bc55e954c
Revises: ac9598c16070, eb23b9f661fa
Create Date: 2026-12-18 15:56:40.365300

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3d2bc55e954c'
down_revision: Union[str, Sequence[str], None] = ('ac9598c16070', 'eb23b9f661fa')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
