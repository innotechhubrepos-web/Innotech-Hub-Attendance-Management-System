"""create_activities_table

Revision ID: 4ab8885c2386
Revises: 396fd4289935
Create Date: 2026-07-30 10:38:14.402547

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '4ab8885c2386'
down_revision: Union[str, None] = '396fd4289935'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create activity_status ENUM (if not exists)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE activity_status AS ENUM ('DRAFT', 'PUBLISHED', 'CANCELLED', 'ARCHIVED');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    # Create activity_priority ENUM (if not exists)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE activity_priority AS ENUM ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    # Create activities table
    op.create_table(
        'activities',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('session_id', sa.UUID(), nullable=True),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category', sa.String(length=100), nullable=False),
        sa.Column('priority', postgresql.ENUM('LOW', 'MEDIUM', 'HIGH', 'CRITICAL', name='activity_priority', create_type=False), nullable=False, server_default='MEDIUM'),
        sa.Column('status', postgresql.ENUM('DRAFT', 'PUBLISHED', 'CANCELLED', 'ARCHIVED', name='activity_status', create_type=False), nullable=False, server_default='DRAFT'),
        sa.Column('created_by', sa.UUID(), nullable=False),
        sa.Column('cancelled_by', sa.UUID(), nullable=True),
        sa.Column('cancelled_reason', sa.Text(), nullable=True),
        sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['session_id'], ['sessions.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.ForeignKeyConstraint(['cancelled_by'], ['users.id'])
    )
    
    # Create indexes
    op.create_index('idx_activities_session', 'activities', ['session_id'])
    op.create_index('idx_activities_created_by', 'activities', ['created_by'])
    op.create_index('idx_activities_status', 'activities', ['status'])
    op.create_index('idx_activities_created_at', 'activities', ['created_at'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('idx_activities_created_at', table_name='activities')
    op.drop_index('idx_activities_status', table_name='activities')
    op.drop_index('idx_activities_created_by', table_name='activities')
    op.drop_index('idx_activities_session', table_name='activities')
    
    # Drop table
    op.drop_table('activities')
    
    # Drop ENUMs (only if they exist and are not used by other tables)
    op.execute('DROP TYPE IF EXISTS activity_priority')
    op.execute('DROP TYPE IF EXISTS activity_status')
