"""create_member_devices_table

Revision ID: a3f9c8e1d562
Revises: b8b7e0970e47
Create Date: 2026-09-07 14:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a3f9c8e1d562'
down_revision: Union[str, None] = 'b8b7e0970e47'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create member_devices table for device registration and tracking
    op.create_table(
        'member_devices',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('member_id', sa.UUID(), nullable=False),
        sa.Column('device_id', sa.UUID(), nullable=False),
        sa.Column('first_seen', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('last_seen', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['member_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('member_id', 'device_id', name='uq_member_device')
    )
    
    # Create indexes for efficient querying
    op.create_index('ix_member_devices_member_id', 'member_devices', ['member_id'])
    op.create_index('ix_member_devices_device_id', 'member_devices', ['device_id'])
    op.create_index('ix_member_devices_member_device', 'member_devices', ['member_id', 'device_id'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_member_devices_member_device', table_name='member_devices')
    op.drop_index('ix_member_devices_device_id', table_name='member_devices')
    op.drop_index('ix_member_devices_member_id', table_name='member_devices')
    
    # Drop table
    op.drop_table('member_devices')
