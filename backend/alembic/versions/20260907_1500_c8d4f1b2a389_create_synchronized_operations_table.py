"""create_synchronized_operations_table

Revision ID: c8d4f1b2a389
Revises: a3f9c8e1d562
Create Date: 2026-09-07 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c8d4f1b2a389'
down_revision: Union[str, None] = 'a3f9c8e1d562'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create synchronized_operations table for cross-request idempotency
    op.create_table(
        'synchronized_operations',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('member_id', sa.UUID(), nullable=False),
        sa.Column('operation_id', sa.UUID(), nullable=False),
        sa.Column('operation_type', sa.String(length=50), nullable=False),
        sa.Column('synchronized_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['member_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('operation_id', name='uq_synchronized_operation_id')
    )
    
    # Create indexes for efficient querying
    op.create_index('ix_synchronized_operations_member_id', 'synchronized_operations', ['member_id'])
    op.create_index('ix_synchronized_operations_operation_id', 'synchronized_operations', ['operation_id'])
    op.create_index('ix_synchronized_operations_member_operation', 'synchronized_operations', ['member_id', 'operation_id'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_synchronized_operations_member_operation', table_name='synchronized_operations')
    op.drop_index('ix_synchronized_operations_operation_id', table_name='synchronized_operations')
    op.drop_index('ix_synchronized_operations_member_id', table_name='synchronized_operations')
    
    # Drop table
    op.drop_table('synchronized_operations')
