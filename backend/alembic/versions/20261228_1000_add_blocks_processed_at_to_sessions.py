"""Add blocks_processed_at column to sessions table for atomic exactly-once processing.

Revision ID: 20261228_1000
Revises: 20261221_1400_create_volunteer_blocks_table
Create Date: 2026-12-28 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20261228_1000'
down_revision = '20261221_1400'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add blocks_processed_at column to sessions table
    # NULL indicates block decrement has not yet been processed for this session
    # Non-NULL timestamp indicates block decrement was processed atomically
    op.add_column(
        'sessions',
        sa.Column(
            'blocks_processed_at',
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Timestamp when block decrements were processed for this session closure"
        )
    )
    
    # Create index for efficient filtering of unprocessed sessions
    op.create_index(
        'idx_sessions_blocks_processed',
        'sessions',
        ['blocks_processed_at'],
        postgresql_where=sa.literal_column("blocks_processed_at IS NULL AND status = 'CLOSED'")
    )


def downgrade() -> None:
    # Drop index
    op.drop_index('idx_sessions_blocks_processed', 'sessions')
    
    # Drop column
    op.drop_column('sessions', 'blocks_processed_at')
