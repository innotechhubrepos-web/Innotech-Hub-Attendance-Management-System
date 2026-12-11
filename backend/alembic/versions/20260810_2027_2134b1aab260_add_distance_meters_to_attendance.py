"""add_distance_meters_to_attendance

Revision ID: 2134b1aab260
Revises: 86cd2c84a220
Create Date: 2026-08-10 20:27:50.814379

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2134b1aab260'
down_revision: Union[str, None] = '86cd2c84a220'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add distance_meters column to attendance_records table
    op.add_column('attendance_records', sa.Column('distance_meters', sa.Float(), nullable=True))
    
    # Set a default value for existing records (0.0 = at boundary)
    op.execute("UPDATE attendance_records SET distance_meters = 0.0 WHERE distance_meters IS NULL")
    
    # Make the column NOT NULL after backfilling
    op.alter_column('attendance_records', 'distance_meters', nullable=False)


def downgrade() -> None:
    # Remove distance_meters column
    op.drop_column('attendance_records', 'distance_meters')
