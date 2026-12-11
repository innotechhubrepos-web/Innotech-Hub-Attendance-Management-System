"""Add assignment source field and make assigned_by nullable.

Revision ID: 20261206_1655_add_assignment_source
Revises: m2task3_active_assignment
Create Date: 2026-12-06 16:55:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import func

# revision identifiers, used by Alembic.
revision = '20261206_1655_add_assignment_source'
down_revision = 'm2task3_active_assignment'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Migration: Add assignment_source field and make assigned_by nullable.
    
    Steps:
    1. Create AssignmentSource enum type
    2. Add source column with server_default for backfill
    3. Make assigned_by nullable
    4. Add CHECK constraint to enforce valid combinations
    5. Drop server_default to enforce explicit values after migration
    """
    
    # Step 1: Create ENUM type
    assignment_source_enum = postgresql.ENUM(
        'ADMIN_ASSIGNED', 'VOLUNTEER_SELECTED',
        name='assignment_source'
    )
    assignment_source_enum.create(op.get_bind())
    
    # Step 2: Add source column with server_default for backfill
    # All existing assignments are ADMIN_ASSIGNED (admin created them)
    op.add_column(
        'activity_assignments',
        sa.Column(
            'source',
            assignment_source_enum,
            server_default='ADMIN_ASSIGNED',
            nullable=False
        )
    )
    
    # Step 3: Make assigned_by nullable
    # Use ALTER COLUMN to modify nullability
    op.alter_column(
        'activity_assignments',
        'assigned_by',
        existing_type=postgresql.UUID(as_uuid=True),
        nullable=True
    )
    
    # Step 4: Drop server_default to prevent new rows from silently using it
    op.alter_column(
        'activity_assignments',
        'source',
        existing_type=assignment_source_enum,
        server_default=None
    )
    
    # Step 5: Add CHECK constraint to enforce valid combinations:
    # (source='ADMIN_ASSIGNED' AND assigned_by IS NOT NULL)
    # OR (source='VOLUNTEER_SELECTED' AND assigned_by IS NULL)
    op.create_check_constraint(
        'ck_assignment_source_consistency',
        'activity_assignments',
        sa.text(
            "(source = 'ADMIN_ASSIGNED' AND assigned_by IS NOT NULL) "
            "OR (source = 'VOLUNTEER_SELECTED' AND assigned_by IS NULL)"
        )
    )


def downgrade() -> None:
    """
    Downgrade: Reverse assignment source migration.
    
    Safety checks:
    - If VOLUNTEER_SELECTED records exist, ALTER COLUMN will fail because
      assigned_by would become NOT NULL but those records have NULL values
    - This is intentional: prevents silent data loss
    - Must manually remove VOLUNTEER_SELECTED records before downgrade
    
    Steps:
    1. Drop CHECK constraint
    2. Make assigned_by NOT NULL (fails if VOLUNTEER_SELECTED records exist)
    3. Drop source column
    4. Drop ENUM type
    """
    
    # Step 1: Drop CHECK constraint
    op.drop_constraint(
        'ck_assignment_source_consistency',
        'activity_assignments',
        type_='check'
    )
    
    # Step 2: Make assigned_by NOT NULL again
    # This will FAIL if any VOLUNTEER_SELECTED records have NULL assigned_by
    # (intentional safety mechanism—must manually clean before downgrade)
    op.alter_column(
        'activity_assignments',
        'assigned_by',
        existing_type=postgresql.UUID(as_uuid=True),
        nullable=False
    )
    
    # Step 3: Drop source column
    op.drop_column('activity_assignments', 'source')
    
    # Step 4: Drop ENUM type
    assignment_source_enum = postgresql.ENUM(
        'ADMIN_ASSIGNED', 'VOLUNTEER_SELECTED',
        name='assignment_source'
    )
    assignment_source_enum.drop(op.get_bind())

