"""extend_activity_history_for_m21_audit

Revision ID: 10d8b194c724
Revises: c8d4f1b2a389
Create Date: 2026-09-08 11:14:31.886503

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '10d8b194c724'
down_revision: Union[str, None] = 'c8d4f1b2a389'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add previous_values column to store entity state before change
    op.add_column('activity_history', 
        sa.Column('previous_values', postgresql.JSONB(astext_type=sa.Text()), nullable=True)
    )
    
    # Add new_values column to store entity state after change
    op.add_column('activity_history',
        sa.Column('new_values', postgresql.JSONB(astext_type=sa.Text()), nullable=True)
    )
    
    # Add retention_days column for configurable retention policy
    # NULL means retain indefinitely (existing records), default 365 days for new records
    op.add_column('activity_history',
        sa.Column('retention_days', sa.Integer(), nullable=True)
    )
    
    # Add actor_id to distinguish between user performing action vs user affected by action
    # This allows tracking admin actions on behalf of members
    op.add_column('activity_history',
        sa.Column('actor_id', postgresql.UUID(as_uuid=True), nullable=True)
    )
    
    # Add index on actor_id for efficient queries
    op.create_index('ix_activity_history_actor_id', 'activity_history', ['actor_id'])
    
    # Add index on retention_days for cleanup queries
    op.create_index('ix_activity_history_retention_days', 'activity_history', ['retention_days'])
    
    # Add foreign key constraint for actor_id
    op.create_foreign_key('fk_activity_history_actor', 'activity_history', 'users', ['actor_id'], ['id'])


def downgrade() -> None:
    # Drop foreign key
    op.drop_constraint('fk_activity_history_actor', 'activity_history', type_='foreignkey')
    
    # Drop indexes
    op.drop_index('ix_activity_history_retention_days', table_name='activity_history')
    op.drop_index('ix_activity_history_actor_id', table_name='activity_history')
    
    # Drop columns
    op.drop_column('activity_history', 'actor_id')
    op.drop_column('activity_history', 'retention_days')
    op.drop_column('activity_history', 'new_values')
    op.drop_column('activity_history', 'previous_values')
