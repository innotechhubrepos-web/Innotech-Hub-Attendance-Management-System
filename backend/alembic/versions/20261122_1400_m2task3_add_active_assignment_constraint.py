"""Add partial unique index for one-active-assignment-per-user constraint (M2 Task 3)

Revision ID: m2task3_active_assignment
Revises: 20260908_1300_add_auth_security
Create Date: 2026-11-22 14:00:00.000000

Implements database-level enforcement of business rule:
"A volunteer can have at most one active assignment at any given time."

Active statuses: ASSIGNED, IN_PROGRESS, UNDER_REVIEW

This migration:
1. Pre-checks for existing violations (volunteers with multiple active assignments)
2. If violations exist, aborts with detailed error reporting
3. Creates a partial unique index on (user_id) filtered by active statuses
4. Documents deployment coordination requirements for concurrent safety

Deployment Safety:
- During pre-check and index creation, write locks are held on activity_assignments table
- Short lock duration (~milliseconds for small tables, seconds for large ones)
- Concurrent requests attempting writes will queue briefly; no data loss
- Rollback available if check fails; migration is fully reversible
- Production deployment should:
  1. Plan for brief write stall during migration (< 1 second typically)
  2. Run during low-traffic window if possible
  3. Monitor application error logs for 409 ACTIVE_ASSIGNMENT_EXISTS during/after
  4. Have downgrade ready (reverses index creation only)
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'm2task3_active_assignment'
down_revision: Union[str, None] = '20260908_1300_add_auth_security'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Create partial unique index enforcing one-active-assignment-per-user.
    
    Pre-checks for violations before creating index.
    If violations exist, aborts migration with detailed error reporting.
    """
    
    # Pre-check: Identify any volunteers with multiple active assignments
    # This check must happen BEFORE we create the constraint that would prevent
    # such assignments going forward.
    #
    # Active statuses are: ASSIGNED, IN_PROGRESS, UNDER_REVIEW
    # Inactive statuses (do not block new assignments): VERIFIED, NEEDS_CHANGES
    
    bind = op.get_context().bind
    
    # Query: Find users with more than one active assignment
    violation_query = sa.text("""
        SELECT
            user_id,
            COUNT(*) as active_count,
            ARRAY_AGG(id ORDER BY created_at DESC) as assignment_ids
        FROM activity_assignments
        WHERE status IN ('ASSIGNED', 'IN_PROGRESS', 'UNDER_REVIEW')
        GROUP BY user_id
        HAVING COUNT(*) > 1
        ORDER BY active_count DESC, user_id
    """)
    
    result = bind.execute(violation_query)
    violations = result.fetchall()
    
    if violations:
        # Format violation details for error message
        violation_details = []
        for row in violations:
            user_id, count, assignment_ids = row
            violation_details.append(
                f"  - User {user_id}: {count} active assignments "
                f"(IDs: {', '.join(str(aid) for aid in assignment_ids)})"
            )
        
        violation_msg = "\n".join(violation_details)
        
        raise RuntimeError(
            f"Migration aborted: Found {len(violations)} volunteer(s) with multiple active assignments. "
            f"Cannot create one-active-assignment-per-user constraint.\n\n"
            f"Affected volunteers and their active assignment counts:\n"
            f"{violation_msg}\n\n"
            f"Required action:\n"
            f"1. Investigate why these volunteers have concurrent active assignments\n"
            f"2. Review business rules: has ACTIVE_ASSIGNMENT_EXISTS check been enforced recently?\n"
            f"3. For each affected volunteer, determine which assignment should remain active\n"
            f"4. Update other assignments to VERIFIED, NEEDS_CHANGES, or archive them\n"
            f"5. Re-run migration after violations are resolved\n\n"
            f"Do NOT delete or automatically resolve these assignments."
        )
    
    # Pre-check passed: No violations found
    # Safe to create the partial unique index
    
    # Create partial unique index on (user_id) for active statuses only
    # This ensures at most one active assignment per user
    # Inactive statuses (VERIFIED, NEEDS_CHANGES) do not participate in this constraint
    op.create_index(
        'idx_active_assignment_per_user',
        'activity_assignments',
        ['user_id'],
        unique=True,
        postgresql_where=sa.text(
            "status IN ('ASSIGNED', 'IN_PROGRESS', 'UNDER_REVIEW')"
        )
    )


def downgrade() -> None:
    """Remove the partial unique index created by this migration."""
    op.drop_index('idx_active_assignment_per_user', table_name='activity_assignments')
