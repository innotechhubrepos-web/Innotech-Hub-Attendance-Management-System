"""Activity Review API endpoints."""

from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.models.user import User
from app.services import review_service
from app.schemas.review import (
    ReviewVerify,
    ReviewNeedsChanges,
    PendingReviewItem,
    ReviewHistoryItem,
    ReviewDetailsRead
)


router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.get("/pending")
async def get_pending_reviews(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all assignments awaiting review.
    
    Only administrators can access pending reviews.
    """
    items = await review_service.get_pending_reviews(db)
    
    return {
        "success": True,
        "message": "Pending reviews retrieved successfully.",
        "data": {
            "items": items
        }
    }


@router.get("/history")
async def get_review_history(
    reviewer_id: Optional[UUID] = Query(None),
    member_id: Optional[UUID] = Query(None),
    decision: Optional[str] = Query(None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Get review history with optional filters.
    
    Only administrators can access review history.
    """
    from app.models.review import ReviewDecision
    
    # Convert decision string to enum if provided
    decision_enum = None
    if decision:
        try:
            decision_enum = ReviewDecision[decision.upper()]
        except KeyError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid decision: {decision}"
            )
    
    items = await review_service.get_review_history(
        db=db,
        reviewer_id=reviewer_id,
        member_id=member_id,
        decision=decision_enum
    )
    
    return {
        "success": True,
        "message": "Review history retrieved successfully.",
        "data": {
            "items": items
        }
    }


@router.get("/{assignment_id}")
async def get_review_details(
    assignment_id: UUID,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed review information for an assignment.
    
    Only administrators can access review details.
    """
    details = await review_service.get_review_details(db, assignment_id)
    
    return {
        "success": True,
        "message": "Review details retrieved successfully.",
        "data": details
    }


@router.post("/{assignment_id}/verify")
async def verify_activity(
    assignment_id: UUID,
    review_data: ReviewVerify,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Verify a completed activity.
    
    Only administrators can verify activities.
    Remarks are optional for verification.
    """
    assignment = await review_service.verify_activity(
        db=db,
        assignment_id=assignment_id,
        reviewer_id=current_user.id,
        remarks=review_data.remarks
    )
    
    return {
        "success": True,
        "message": "Activity verified successfully.",
        "data": {
            "status": assignment.status.value
        }
    }


@router.post("/{assignment_id}/needs-changes")
async def request_changes(
    assignment_id: UUID,
    review_data: ReviewNeedsChanges,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Request changes to a submitted activity.
    
    Only administrators can request changes.
    Remarks are mandatory when requesting changes.
    """
    assignment = await review_service.request_changes(
        db=db,
        assignment_id=assignment_id,
        reviewer_id=current_user.id,
        remarks=review_data.remarks
    )
    
    return {
        "success": True,
        "message": "Review completed. Changes requested.",
        "data": {
            "status": assignment.status.value
        }
    }
