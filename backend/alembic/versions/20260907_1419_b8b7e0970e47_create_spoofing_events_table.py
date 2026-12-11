"""create_spoofing_events_table

Revision ID: b8b7e0970e47
Revises: 62adb4422f39
Create Date: 2026-09-07 14:19:50.134764

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b8b7e0970e47'
down_revision: Union[str, None] = '62adb4422f39'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create spoofing_events table per documented schema
    op.create_table(
        'spoofing_events',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('attendance_id', sa.UUID(), nullable=True),
        sa.Column('event_id', sa.UUID(), nullable=True),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('detection_type', sa.String(length=100), nullable=False),
        sa.Column('confidence', sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('device_information', sa.dialects.postgresql.JSONB(), nullable=True),
        sa.Column('location_snapshot', sa.dialects.postgresql.JSONB(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['attendance_id'], ['attendance_records.id'], ),
        sa.ForeignKeyConstraint(['event_id'], ['sessions.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes
    op.create_index('ix_spoofing_events_user_id', 'spoofing_events', ['user_id'])
    op.create_index('ix_spoofing_events_detection_type', 'spoofing_events', ['detection_type'])
    op.create_index('ix_spoofing_events_created_at', 'spoofing_events', ['created_at'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_spoofing_events_created_at', table_name='spoofing_events')
    op.drop_index('ix_spoofing_events_detection_type', table_name='spoofing_events')
    op.drop_index('ix_spoofing_events_user_id', table_name='spoofing_events')
    
    # Drop table
    op.drop_table('spoofing_events')
