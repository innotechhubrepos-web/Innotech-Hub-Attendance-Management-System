"""add_checkout_and_duration_fields

Revision ID: 396fd4289935
Revises: eb1ce22e072d
Create Date: 2026-07-27 21:35:00.962536

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '396fd4289935'
down_revision: Union[str, None] = 'eb1ce22e072d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add check-out and duration tracking columns to attendance_records
    op.add_column('attendance_records', sa.Column('check_out_time', sa.TIMESTAMP(timezone=True), nullable=True))
    op.add_column('attendance_records', sa.Column('attendance_duration_minutes', sa.Integer(), nullable=True))
    op.add_column('attendance_records', sa.Column('outside_duration_minutes', sa.Integer(), nullable=True))
    op.add_column('attendance_records', sa.Column('checked_out', sa.Boolean(), nullable=False, server_default='false'))


def downgrade() -> None:
    # Remove check-out and duration tracking columns
    op.drop_column('attendance_records', 'checked_out')
    op.drop_column('attendance_records', 'outside_duration_minutes')
    op.drop_column('attendance_records', 'attendance_duration_minutes')
    op.drop_column('attendance_records', 'check_out_time')
