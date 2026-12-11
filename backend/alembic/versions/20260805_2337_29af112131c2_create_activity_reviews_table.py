"""create_activity_reviews_table

Revision ID: 29af112131c2
Revises: 836ca49eaad1
Create Date: 2026-08-05 23:37:02.713456

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '29af112131c2'
down_revision: Union[str, None] = '836ca49eaad1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add NEEDS_CHANGES to assignment_status enum
    op.execute("ALTER TYPE assignment_status ADD VALUE IF NOT EXISTS 'NEEDS_CHANGES'")
    
    # Create review_decision enum
    review_decision_enum = postgresql.ENUM(
        'VERIFIED',
        'NEEDS_CHANGES',
        name='review_decision',
        create_type=False
    )
    review_decision_enum.create(op.get_bind(), checkfirst=True)
    
    # Create activity_reviews table
    op.create_table(
        'activity_reviews',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('assignment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('reviewer_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('decision', postgresql.ENUM('VERIFIED', 'NEEDS_CHANGES', name='review_decision', create_type=False), nullable=False),
        sa.Column('remarks', sa.Text(), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['assignment_id'], ['activity_assignments.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['reviewer_id'], ['users.id']),
        sa.CheckConstraint(
            "decision <> 'NEEDS_CHANGES' OR remarks IS NOT NULL",
            name='ck_activity_reviews_remarks_required'
        )
    )
    
    # Create indexes
    op.create_index('idx_activity_reviews_assignment', 'activity_reviews', ['assignment_id'])
    op.create_index('idx_activity_reviews_reviewer', 'activity_reviews', ['reviewer_id'])
    op.create_index('idx_activity_reviews_decision', 'activity_reviews', ['decision'])
    op.create_index('idx_activity_reviews_reviewed_at', 'activity_reviews', ['reviewed_at'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('idx_activity_reviews_reviewed_at', 'activity_reviews')
    op.drop_index('idx_activity_reviews_decision', 'activity_reviews')
    op.drop_index('idx_activity_reviews_reviewer', 'activity_reviews')
    op.drop_index('idx_activity_reviews_assignment', 'activity_reviews')
    
    # Drop table
    op.drop_table('activity_reviews')
    
    # Drop review_decision enum
    op.execute('DROP TYPE IF EXISTS review_decision')
    
    # Note: Cannot remove NEEDS_CHANGES from assignment_status enum without recreating it
    # This would require more complex migration with temporary table
