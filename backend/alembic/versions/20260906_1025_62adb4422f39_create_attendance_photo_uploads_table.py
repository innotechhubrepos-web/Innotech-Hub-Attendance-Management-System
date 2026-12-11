"""create_attendance_photo_uploads_table

Revision ID: 62adb4422f39
Revises: activity_history_001
Create Date: 2026-09-06 10:25:41.574422

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '62adb4422f39'
down_revision: Union[str, None] = 'activity_history_001'  # The actual revision ID, not the variable name
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create attendance_photo_uploads table
    op.create_table(
        'attendance_photo_uploads',
        sa.Column('id', sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('member_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('device_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('photo_reference', sa.String(500), nullable=False, unique=True),
        sa.Column('uploaded_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('associated_checkin_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['member_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['associated_checkin_id'], ['attendance_records.id'], ondelete='SET NULL'),
    )
    
    # Create indexes
    op.create_index('ix_attendance_photo_uploads_member_id', 'attendance_photo_uploads', ['member_id'])
    op.create_index('ix_attendance_photo_uploads_associated_checkin_id', 'attendance_photo_uploads', ['associated_checkin_id'])
    op.create_index(
        'ix_attendance_photo_uploads_orphan',
        'attendance_photo_uploads',
        ['uploaded_at'],
        postgresql_where=sa.text('associated_checkin_id IS NULL')
    )


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_attendance_photo_uploads_orphan', table_name='attendance_photo_uploads')
    op.drop_index('ix_attendance_photo_uploads_associated_checkin_id', table_name='attendance_photo_uploads')
    op.drop_index('ix_attendance_photo_uploads_member_id', table_name='attendance_photo_uploads')
    
    # Drop table
    op.drop_table('attendance_photo_uploads')
