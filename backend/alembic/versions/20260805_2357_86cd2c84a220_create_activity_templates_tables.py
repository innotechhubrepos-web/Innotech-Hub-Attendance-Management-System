"""create_activity_templates_tables

Revision ID: 86cd2c84a220
Revises: 29af112131c2
Create Date: 2026-08-05 23:57:44.116091

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '86cd2c84a220'
down_revision: Union[str, None] = '29af112131c2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create activity_templates table
    op.create_table(
        'activity_templates',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('event_type', sa.String(100), nullable=False),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.UniqueConstraint('event_type', 'name', name='uq_template_name')
    )
    
    # Create indexes for activity_templates
    op.create_index('idx_activity_templates_event_type', 'activity_templates', ['event_type'])
    op.create_index('idx_activity_templates_created_by', 'activity_templates', ['created_by'])
    
    # Create activity_template_items table
    op.create_table(
        'activity_template_items',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('template_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category', sa.String(100), nullable=False),
        sa.Column('priority', postgresql.ENUM('LOW', 'MEDIUM', 'HIGH', 'CRITICAL', name='activity_priority', create_type=False), nullable=False, server_default='MEDIUM'),
        sa.Column('display_order', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['template_id'], ['activity_templates.id'], ondelete='CASCADE'),
        sa.CheckConstraint('display_order > 0', name='ck_template_item_display_order')
    )
    
    # Create indexes for activity_template_items
    op.create_index('idx_template_items_template', 'activity_template_items', ['template_id'])
    op.create_index('idx_template_items_order', 'activity_template_items', ['template_id', 'display_order'])


def downgrade() -> None:
    # Drop indexes for activity_template_items
    op.drop_index('idx_template_items_order', 'activity_template_items')
    op.drop_index('idx_template_items_template', 'activity_template_items')
    
    # Drop activity_template_items table
    op.drop_table('activity_template_items')
    
    # Drop indexes for activity_templates
    op.drop_index('idx_activity_templates_created_by', 'activity_templates')
    op.drop_index('idx_activity_templates_event_type', 'activity_templates')
    
    # Drop activity_templates table
    op.drop_table('activity_templates')
