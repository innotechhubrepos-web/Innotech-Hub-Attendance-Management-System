"""Create volunteer_blocks table for Phase 2 blocking.

Revision ID: 20261221_1400
Revises: 20261122_1400_m2task3_add_active_assignment_constraint
Create Date: 2026-12-21 14:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import func

# revision identifiers, used by Alembic.
revision = '20261221_1400'
down_revision = '20261206_1655_add_assignment_source'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create BlockStatus enum type
    block_status_enum = postgresql.ENUM('ACTIVE', 'COMPLETED', 'REMOVED', name='blockstatus')
    block_status_enum.create(op.get_bind())
    
    # Create volunteer_blocks table
    op.create_table(
        'volunteer_blocks',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('volunteer_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('status', block_status_enum, server_default='ACTIVE', nullable=False),
        sa.Column('reason', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('blocked_events_initial', sa.Integer(), server_default='3', nullable=False),
        sa.Column('blocked_events_remaining', sa.Integer(), server_default='3', nullable=False),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('removed_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('removal_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=func.now(), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('removed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False),
        sa.ForeignKeyConstraint(['volunteer_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.ForeignKeyConstraint(['removed_by'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes
    op.create_index('idx_volunteer_blocks_volunteer', 'volunteer_blocks', ['volunteer_id'])
    op.create_index('idx_volunteer_blocks_status', 'volunteer_blocks', ['status'])
    op.create_index('idx_volunteer_blocks_created', 'volunteer_blocks', ['created_at'])
    
    # Create unique constraint for one ACTIVE block per volunteer
    op.create_unique_constraint(
        'idx_one_active_per_volunteer',
        'volunteer_blocks',
        ['volunteer_id'],
        postgresql_where=sa.literal_column("status = 'ACTIVE'")
    )


def downgrade() -> None:
    # Drop unique constraint
    op.drop_constraint('idx_one_active_per_volunteer', 'volunteer_blocks', type_='unique')
    
    # Drop indexes
    op.drop_index('idx_volunteer_blocks_created', 'volunteer_blocks')
    op.drop_index('idx_volunteer_blocks_status', 'volunteer_blocks')
    op.drop_index('idx_volunteer_blocks_volunteer', 'volunteer_blocks')
    
    # Drop table
    op.drop_table('volunteer_blocks')
    
    # Drop enum type
    block_status_enum = postgresql.ENUM('ACTIVE', 'COMPLETED', 'REMOVED', name='blockstatus')
    block_status_enum.drop(op.get_bind())
