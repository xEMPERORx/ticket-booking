"""create password field nullable

Revision ID: 5521b830227f
Revises: a1f044f38a60
Create Date: 2026-04-01 21:19:11.763139

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5521b830227f'
down_revision: Union[str, Sequence[str], None] = 'a1f044f38a60'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column('users', 'password',
               existing_type=sa.String(),
               nullable=True)


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column('users', 'password',
               existing_type=sa.String(),
               nullable=False)
