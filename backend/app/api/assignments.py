"""Activity assignment API routes."""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.models.user import User
from app.schemas.activity_assignment import (
    AssignmentCreate,
    AssignmentRead,
    MyAssignmentItem,
    MyAssignmentsPaginated
)
from app.services import activity_assignment_service
import math

router = APIRouter()


@router.post(
    "/activities/{activity_id}/assign",
    response_model=dict,
    status_code=201
)
async def assign_activity(
    activity_id: UUID,
    data: AssignmentCreate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Assign one activity to one or more members.
    
    Only administrators can assign activities.
    Activity must be in PUBLISHED state.
    Creates independent assignment for each member.
    Duplicate assignments are prevented.
    """
    assignments = await activity_assignment_service.assign_members(
        activity_id=activity_id,
        data=data,
        admin_id=current_user.id,
        db=db
    )
    
    return {
        "success": True,
        "message": "Activity assigned successfully.",
        "data": {
            "activity_id": str(activity_id),
            "assigned_members": len(assignments)
        }
    }


@router.get(
    "/activities/{activity_id}/assignments",
    response_model=dict
)
async def get_activity_assignments(
    activity_id: UUID,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Retrieve all assignments for a specific activity.
    
    Only administrators can view activity assignments.
    Admin must own the activity (created it).
    Returns list of assignments with member details.
    """
    assignments = await activity_assignment_service.get_activity_assignments(
        activity_id=activity_id,
        admin_id=current_user.id,
        db=db
    )
    
    # Format response
    assignment_data = [
        {
            "assignment_id": str(assignment.id),
            "member_id": str(assignment.user_id),
            "member_name": assignment.member.email.split('@')[0],  # Use email prefix as name
            "status": assignment.status.value,
            "assigned_at": assignment.created_at.isoformat()
        }
        for assignment in assignments
    ]
    
    return {
        "success": True,
        "message": "Assignments retrieved successfully.",
        "data": assignment_data
    }


@router.get(
    "/assignments/me",
    response_model=dict
)
async def get_my_assignments(
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Retrieve all assignments for the authenticated member.
    
    Returns paginated list of assigned activities.
    Includes activity details like title, priority, status, and due time.
    Ordered by creation date (newest first).
    """
    assignments, total_count = await activity_assignment_service.get_member_assignments(
        member_id=current_user.id,
        db=db,
        page=page,
        page_size=page_size
    )
    
    # Format response
    items = [
        {
            "assignment_id": str(assignment.id),
            "activity_id": str(assignment.activity_id),
            "title": assignment.activity.title,
            "priority": assignment.activity.priority.value,
            "status": assignment.status.value,
            "due_time": None  # M13 doesn't include due dates
        }
        for assignment in assignments
    ]
    
    total_pages = math.ceil(total_count / page_size) if total_count > 0 else 1
    
    return {
        "success": True,
        "message": "Assigned activities retrieved successfully.",
        "data": {
            "items": items,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total_records": total_count,
                "total_pages": total_pages
            }
        }
    }


@router.get(
    "/assignments/{assignment_id}",
    response_model=dict
)
async def get_assignment(
    assignment_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a single assignment by ID.
    
    Member can view their own assignments.
    Admin can view assignments for activities they created.
    """
    assignment = await activity_assignment_service.get_assignment(
        assignment_id=assignment_id,
        user_id=current_user.id,
        user_role=current_user.role,
        db=db
    )
    
    return {
        "success": True,
        "message": "Assignment retrieved successfully.",
        "data": {
            "assignment_id": str(assignment.id),
            "activity_id": str(assignment.activity_id),
            "member_id": str(assignment.user_id),
            "status": assignment.status.value,
            "started_at": assignment.started_at.isoformat() if assignment.started_at else None,
            "submitted_at": assignment.submitted_at.isoformat() if assignment.submitted_at else None,
            "verified_at": assignment.verified_at.isoformat() if assignment.verified_at else None,
            "assigned_at": assignment.created_at.isoformat()
        }
    }


@router.delete(
    "/assignments/{assignment_id}",
    response_model=dict
)
async def remove_assignment(
    assignment_id: UUID,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Remove an assignment from a member.
    
    Only administrators can remove assignments.
    Admin must own the activity.
    Cannot remove assignments that have been started.
    Only assignments in ASSIGNED status can be removed.
    """
    await activity_assignment_service.remove_assignment(
        assignment_id=assignment_id,
        admin_id=current_user.id,
        db=db
    )
    
    return {
        "success": True,
        "message": "Assignment removed successfully."
    }
