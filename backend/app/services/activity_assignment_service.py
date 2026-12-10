"""Activity assignment service - business logic for assigning activities to members with M21 audit logging."""

from datetime import datetime, timezone
from typing import List
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload
from sqlalchemy.exc import IntegrityError

from app.models.activity import Activity, ActivityStatus
from app.models.activity_assignment import ActivityAssignment, AssignmentStatus
from app.models.user import User
from app.schemas.activity_assignment import AssignmentCreate


async def has_active_assignment(user_id: UUID, db: AsyncSession) -> bool:
    """
    Check if user has any active assignment (ASSIGNED, IN_PROGRESS, UNDER_REVIEW).
    
    Active statuses are those that occupy the volunteer's global active-assignment slot.
    This is a preliminary application-level check; the database constraint provides
    the final enforcement.
    
    Args:
        user_id: Volunteer to check
        db: Database session
        
    Returns:
        True if user has at least one active assignment, False otherwise
    """
    result = await db.execute(
        select(ActivityAssignment).where(
            and_(
                ActivityAssignment.user_id == user_id,
                ActivityAssignment.status.in_([
                    AssignmentStatus.ASSIGNED,
                    AssignmentStatus.IN_PROGRESS,
                    AssignmentStatus.UNDER_REVIEW
                ])
            )
        ).limit(1)  # Only need to know if one exists
    )
    return result.scalar_one_or_none() is not None


async def assign_members(
    activity_id: UUID,
    data: AssignmentCreate,
    admin_id: UUID,
    db: AsyncSession
) -> List[ActivityAssignment]:
    """
    Assign one activity to one or more members with M21 audit logging.
    
    Business rules:
    - Activity must be in PUBLISHED state
    - Only admins can assign activities
    - Duplicate assignments to same activity prevented by unique constraint
    - GLOBAL: Each volunteer can have only ONE active assignment
    
    Safe IntegrityError handling:
    - Application checks for active assignments first (application layer)
    - Database index constraint provides final enforcement (database layer)
    - If constraint violated despite app check, rollback + return 409
    
    Args:
        activity_id: Activity to assign
        data: Assignment creation data with member_ids
        admin_id: Admin creating assignments
        db: Database session
        
    Returns:
        List of created assignments
        
    Raises:
        HTTPException 404: Activity not found
        HTTPException 409: Activity not published, duplicate for same activity, or active assignment exists
        HTTPException 400: Member not found or invalid
    """
    # Fetch activity
    result = await db.execute(
        select(Activity).where(Activity.id == activity_id)
    )
    activity = result.scalar_one_or_none()
    
    if not activity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ACTIVITY_NOT_FOUND", "message": "Activity not found"}
        )
    
    # Verify activity is published
    if activity.status != ActivityStatus.PUBLISHED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "ACTIVITY_NOT_PUBLISHED",
                "message": "Activity must be published before assignment"
            }
        )
    
    # Validate all members exist and have member role
    member_ids_set = set(data.member_ids)
    result = await db.execute(
        select(User).where(
            and_(
                User.id.in_(member_ids_set),
                User.role == "member"
            )
        )
    )
    valid_members = result.scalars().all()
    valid_member_ids = {member.id for member in valid_members}
    
    if len(valid_member_ids) != len(member_ids_set):
        invalid_ids = member_ids_set - valid_member_ids
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_MEMBERS",
                "message": f"Invalid or non-member user IDs: {list(invalid_ids)}"
            }
        )
    
    # Check for existing assignments to same activity (duplicate prevention)
    result = await db.execute(
        select(ActivityAssignment).where(
            and_(
                ActivityAssignment.activity_id == activity_id,
                ActivityAssignment.user_id.in_(member_ids_set)
            )
        )
    )
    existing_assignments = result.scalars().all()
    existing_member_ids = {assignment.user_id for assignment in existing_assignments}
    
    # Only create assignments for members who don't have one
    new_member_ids = member_ids_set - existing_member_ids
    
    if not new_member_ids:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "DUPLICATE_ASSIGNMENTS",
                "message": "All specified members already have assignments for this activity"
            }
        )
    
    # NEW: Application-layer check for active assignments (defensive check)
    # This prevents most conflicts, but database constraint is the final safety mechanism
    members_with_active = []
    for member_id in new_member_ids:
        if await has_active_assignment(member_id, db):
            members_with_active.append(member_id)
    
    if members_with_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "ACTIVE_ASSIGNMENT_EXISTS",
                "message": "Cannot assign: member(s) have active assignments",
                "member_ids": [str(mid) for mid in members_with_active]
            }
        )
    
    # Create assignments
    assignments = []
    now = datetime.now(timezone.utc)
    
    for member_id in new_member_ids:
        assignment = ActivityAssignment(
            activity_id=activity_id,
            user_id=member_id,
            assigned_by=admin_id,
            status=AssignmentStatus.ASSIGNED,
            created_at=now,
            updated_at=now
        )
        db.add(assignment)
        assignments.append(assignment)
    
    # CRITICAL: Use try/except for IntegrityError at flush time
    # This catches constraint violations from concurrent requests
    try:
        await db.flush()
    except IntegrityError as e:
        # Must rollback failed transaction immediately
        await db.rollback()
        
        # Extract constraint name from the original asyncpg error
        # asyncpg provides constraint_name directly
        constraint_name = None
        if hasattr(e, 'orig') and e.orig is not None:
            # asyncpg error has constraint_name attribute
            if hasattr(e.orig, 'constraint_name'):
                constraint_name = e.orig.constraint_name
        
        # Map constraint name to business logic error
        if constraint_name == 'idx_active_assignment_per_user':
            # OUR constraint: global one-active-assignment violated
            # This can happen if another concurrent request created an assignment
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "ACTIVE_ASSIGNMENT_EXISTS",
                    "message": "Cannot assign: member already has active assignment (concurrent request)"
                }
            )
        elif constraint_name == 'uq_activity_assignment':
            # Existing constraint: duplicate assignment to same activity (should not happen, already checked)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "DUPLICATE_ASSIGNMENTS",
                    "message": "Member already assigned to this activity (concurrent request)"
                }
            )
        else:
            # UNKNOWN IntegrityError - preserve for investigation
            # Re-raise so error logging captures the original constraint name and details
            raise
    
    # M21: Audit admin assignment for each member
    from app.services.audit_log_service import record_event
    from app.models.activity_history import HistoryCategory, ActivityType
    
    for member_id in new_member_ids:
        try:
            await record_event(
                db=db,
                user_id=member_id,  # Affected user (member)
                category=HistoryCategory.ADMIN,
                activity_type=ActivityType.ACTIVITY_ASSIGNED,
                title="Activity Assigned by Admin",
                description=f"Admin assigned activity '{activity.title}' to member",
                extra_data={
                    "activity_id": str(activity_id),
                    "activity_title": activity.title,
                    "admin_assigned": True
                },
                actor_id=admin_id,  # Admin performed the action
                retention_days=365
            )
        except Exception:
            # Don't let audit failure prevent assignment
            pass
    
    await db.commit()
    
    # Create notifications for assigned members (non-blocking)
    try:
        from app.services.notification_service import NotificationService
        from app.models.notification import NotificationType
        notification_service = NotificationService(db)
        
        for member_id in new_member_ids:
            await notification_service.create_notification(
                user_id=member_id,
                notification_type=NotificationType.ACTIVITY_ASSIGNED,
                title="Activity Assigned",
                message=f"You have been assigned to: {activity.title}",
                event_id=activity.session_id if hasattr(activity, 'session_id') else None
            )
    except Exception as e:
        # Log notification creation failure but don't fail the assignment
        import logging
        logging.warning(f"Failed to create ACTIVITY_ASSIGNED notification: {str(e)}")
    
    # Refresh to get relationships
    for assignment in assignments:
        await db.refresh(assignment)
    
    return assignments


async def get_activity_assignments(
    activity_id: UUID,
    admin_id: UUID,
    db: AsyncSession
) -> List[ActivityAssignment]:
    """
    Get all assignments for a specific activity.
    
    Business rules:
    - Only admins can view activity assignments
    - Admin must own the activity (created it)
    
    Args:
        activity_id: Activity ID
        admin_id: Admin requesting assignments
        db: Database session
        
    Returns:
        List of assignments
        
    Raises:
        HTTPException 404: Activity not found or not owned by admin
    """
    # Fetch activity and verify ownership
    result = await db.execute(
        select(Activity).where(Activity.id == activity_id)
    )
    activity = result.scalar_one_or_none()
    
    if not activity or activity.created_by != admin_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ACTIVITY_NOT_FOUND", "message": "Activity not found"}
        )
    
    # Fetch assignments with member details
    result = await db.execute(
        select(ActivityAssignment)
        .where(ActivityAssignment.activity_id == activity_id)
        .options(joinedload(ActivityAssignment.member))
        .order_by(ActivityAssignment.created_at.desc())
    )
    assignments = result.scalars().unique().all()
    
    return assignments


async def get_member_assignments(
    member_id: UUID,
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20
) -> tuple[List[ActivityAssignment], int]:
    """
    Get all assignments for a specific member with pagination.
    
    Business rules:
    - Members can only view their own assignments
    - Ordered by created_at descending (newest first)
    - Includes activity details
    
    Args:
        member_id: Member user ID
        db: Database session
        page: Page number (1-indexed)
        page_size: Number of items per page
        
    Returns:
        Tuple of (assignments list, total count)
    """
    # Count total assignments
    count_result = await db.execute(
        select(ActivityAssignment)
        .where(ActivityAssignment.user_id == member_id)
    )
    total_count = len(count_result.scalars().all())
    
    # Fetch paginated assignments with activity details
    offset = (page - 1) * page_size
    result = await db.execute(
        select(ActivityAssignment)
        .where(ActivityAssignment.user_id == member_id)
        .options(joinedload(ActivityAssignment.activity))
        .order_by(ActivityAssignment.created_at.desc())
        .limit(page_size)
        .offset(offset)
    )
    assignments = result.scalars().unique().all()
    
    return assignments, total_count


async def get_assignment(
    assignment_id: UUID,
    user_id: UUID,
    user_role: str,
    db: AsyncSession
) -> ActivityAssignment:
    """
    Get a single assignment by ID.
    
    Business rules:
    - Members can only view their own assignments
    - Admins can view assignments for activities they created
    
    Args:
        assignment_id: Assignment ID
        user_id: User requesting assignment
        user_role: User's role (member or admin)
        db: Database session
        
    Returns:
        Assignment
        
    Raises:
        HTTPException 404: Assignment not found or not authorized
    """
    # Fetch assignment with activity
    result = await db.execute(
        select(ActivityAssignment)
        .where(ActivityAssignment.id == assignment_id)
        .options(joinedload(ActivityAssignment.activity))
    )
    assignment = result.scalar_one_or_none()
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ASSIGNMENT_NOT_FOUND", "message": "Assignment not found"}
        )
    
    # Authorization check
    if user_role == "member":
        # Member can only view their own assignments
        if assignment.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ASSIGNMENT_NOT_FOUND", "message": "Assignment not found"}
            )
    else:
        # Admin can view assignments for activities they created
        if assignment.activity.created_by != user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ASSIGNMENT_NOT_FOUND", "message": "Assignment not found"}
            )
    
    return assignment


async def remove_assignment(
    assignment_id: UUID,
    admin_id: UUID,
    db: AsyncSession
) -> None:
    """
    Remove an assignment from a member with M21 audit logging.
    
    Business rules:
    - Only admins can remove assignments
    - Admin must own the activity
    - Cannot remove assignments that have been started
    - Can only remove assignments in ASSIGNED status
    
    Args:
        assignment_id: Assignment to remove
        admin_id: Admin removing assignment
        db: Database session
        
    Raises:
        HTTPException 404: Assignment not found or not owned
        HTTPException 409: Assignment already started
    """
    # Fetch assignment with activity
    result = await db.execute(
        select(ActivityAssignment)
        .where(ActivityAssignment.id == assignment_id)
        .options(joinedload(ActivityAssignment.activity))
    )
    assignment = result.scalar_one_or_none()
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ASSIGNMENT_NOT_FOUND", "message": "Assignment not found"}
        )
    
    # Verify admin owns the activity
    if assignment.activity.created_by != admin_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ASSIGNMENT_NOT_FOUND", "message": "Assignment not found"}
        )
    
    # Check if assignment can be removed
    if assignment.status != AssignmentStatus.ASSIGNED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "ASSIGNMENT_STARTED",
                "message": "Cannot remove assignment that has been started"
            }
        )
    
    # Capture info for audit before deletion
    member_id = assignment.user_id
    activity_title = assignment.activity.title
    activity_id = assignment.activity_id
    
    # Delete assignment
    await db.delete(assignment)
    await db.flush()
    
    # M21: Audit admin assignment removal
    from app.services.audit_log_service import record_event
    from app.models.activity_history import HistoryCategory, ActivityType
    
    try:
        await record_event(
            db=db,
            user_id=member_id,  # Affected user (member)
            category=HistoryCategory.ADMIN,
            activity_type=ActivityType.ACTIVITY_UPDATED,
            title="Activity Assignment Removed by Admin",
            description=f"Admin removed assignment for activity '{activity_title}'",
            extra_data={
                "activity_id": str(activity_id),
                "activity_title": activity_title,
                "assignment_id": str(assignment_id),
                "admin_removed": True
            },
            previous_values={"assigned": True},
            new_values={"assigned": False},
            actor_id=admin_id,  # Admin performed the action
            retention_days=365
        )
    except Exception:
        pass
    
    await db.commit()
