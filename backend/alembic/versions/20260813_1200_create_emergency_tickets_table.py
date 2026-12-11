"""create_emergency_tickets_table

Revision ID: 3f8e9d5c7b2a
Revises: 2134b1aab260
Create Date: 2026-08-13 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '3f8e9d5c7b2a'
down_revision: Union[str, None] = '2134b1aab260'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create emergency_tickets table
    # Note: ticket_status enum type already exists in database
    op.create_table(
        'emergency_tickets',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('attendance_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('event_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('reason', sa.String(length=255), nullable=False),
        sa.Column('description', sa.String(length=100), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='PENDING'),
        sa.Column('admin_notes', sa.Text(), nullable=True),
        sa.Column('reviewed_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['attendance_id'], ['attendance_records.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['event_id'], ['sessions.id']),
        sa.ForeignKeyConstraint(['reviewed_by'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes
    op.create_index('idx_emergency_tickets_attendance', 'emergency_tickets', ['attendance_id'])
    op.create_index('idx_emergency_tickets_user', 'emergency_tickets', ['user_id'])
    op.create_index('idx_emergency_tickets_event', 'emergency_tickets', ['event_id'])
    op.create_index('idx_emergency_tickets_status', 'emergency_tickets', ['status'])
    
    # Create unique partial index for one PENDING ticket per attendance
    op.create_index(
        'idx_one_pending_per_attendance',
        'emergency_tickets',
        ['attendance_id'],
        unique=True,
        postgresql_where=sa.text("status = 'PENDING'")
    )


def downgrade() -> None:
    # Drop indexes
    op.drop_index('idx_one_pending_per_attendance', table_name='emergency_tickets')
    op.drop_index('idx_emergency_tickets_status', table_name='emergency_tickets')
    op.drop_index('idx_emergency_tickets_event', table_name='emergency_tickets')
    op.drop_index('idx_emergency_tickets_user', table_name='emergency_tickets')
    op.drop_index('idx_emergency_tickets_attendance', table_name='emergency_tickets')
    
    # Drop table
    op.drop_table('emergency_tickets')
    
    # Note: We don't drop the enum type as it might be used by other tables
