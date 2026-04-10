"""add booking seat

Revision ID: 47f13e50ae2f
Revises: 41668024b212
Create Date: 2026-04-09 11:03:24.801010

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '47f13e50ae2f'
down_revision: Union[str, Sequence[str], None] = '41668024b212'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'booking_seats',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('booking_id', sa.Integer(), nullable=False),
        sa.Column('show_seat_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['booking_id'], ['bookings.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['show_seat_id'], ['show_seats.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('show_seat_id', name='uq_booking_seat_show_seat')
    )

    op.drop_constraint('bookings_seat_id_fkey', 'bookings', type_='foreignkey')
    op.drop_column('bookings', 'seat_id')



def downgrade() -> None:
    """Downgrade schema."""
    op.add_column('bookings', sa.Column('seat_id', sa.Integer(), nullable=True))
    op.create_foreign_key('bookings_seat_id_fkey', 'bookings', 'show_seats', ['seat_id'], ['id'])
    op.drop_table('booking_seats')
