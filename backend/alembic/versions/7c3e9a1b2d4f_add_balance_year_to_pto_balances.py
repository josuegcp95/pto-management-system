"""add balance_year to pto_balances

Revision ID: 7c3e9a1b2d4f
Revises: 1995f5af4c92
Create Date: 2026-11-29 21:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '7c3e9a1b2d4f'
down_revision: Union[str, Sequence[str], None] = '1995f5af4c92'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Existing balances are this year's (2026) balances."""
    op.add_column(
        'pto_balances',
        sa.Column('balance_year', sa.Integer(), nullable=False, server_default='2026'),
    )
    # New rows get the year from the application, not a fixed default.
    op.alter_column('pto_balances', 'balance_year', server_default=None)


def downgrade() -> None:
    op.drop_column('pto_balances', 'balance_year')
