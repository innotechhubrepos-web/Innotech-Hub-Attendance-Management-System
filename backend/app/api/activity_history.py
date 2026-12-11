"""Activity History API routes."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from typing import Optional
from uuid import UUID

from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.services import activity_history_service
from app.models.activity_history import HistoryCategory, ActivityType
from app.schemas.activity_history import ActivityHistoryListResponse

router = APIRouter()


@router.get("/me", response_model=ActivityHistoryListResponse)
async def get_my_history(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=100, description="Records per page"),
    category: Optional[HistoryCategory] = Query(None, description="Filter by category"),
    activity_type: Optional[ActivityType] = Query(None, description="Filter by activity type"),
    event_id: Optional[UUID] = Query(None, description="Filter by event"),
    from_date: Optional[datetime] = Query(None, alias="from", description="Start date"),
    to_date: Optional[datetime] = Query(None, alias="to", description="End date"),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get authenticated member's activity history.
    
    Per API Contract: GET /activity/me
    
    Returns chronological history of check-ins, activities, presence events, etc.
    """
    # ISSUE #2 FIX: current_user is User object, access .id directly
    history = await activity_history_service.get_member_history(
        db=db,
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        category=category,
        activity_type=activity_type,
        event_id=event_id,
        from_date=from_date,
        to_date=to_date
    )
    
    return history


@router.get("/{user_id}", response_model=ActivityHistoryListResponse)
async def get_user_history(
    user_id: UUID,
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=100, description="Records per page"),
    category: Optional[HistoryCategory] = Query(None, description="Filter by category"),
    activity_type: Optional[ActivityType] = Query(None, description="Filter by activity type"),
    event_id: Optional[UUID] = Query(None, description="Filter by event"),
    from_date: Optional[datetime] = Query(None, alias="from", description="Start date"),
    to_date: Optional[datetime] = Query(None, alias="to", description="End date"),
    current_user=Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Get activity history for a specific user (admin only).
    
    Per API Contract: GET /activity/{user_id}
    
    Returns chronological history of check-ins, activities, presence events, etc.
    """
    history = await activity_history_service.get_member_history(
        db=db,
        user_id=user_id,
        page=page,
        page_size=page_size,
        category=category,
        activity_type=activity_type,
        event_id=event_id,
        from_date=from_date,
        to_date=to_date
    )
    
    return history
