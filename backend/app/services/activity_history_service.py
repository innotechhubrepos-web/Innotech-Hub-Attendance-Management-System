"""Service layer for activity history operations."""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from datetime import datetime
from uuid import UUID
from typing import Optional

from app.models.activity_history import ActivityHistory, HistoryCategory, ActivityType
from app.schemas.activity_history import ActivityHistoryRead, ActivityHistoryListResponse


async def get_member_history(
    db: AsyncSession,
    user_id: UUID,
    page: int = 1,
    page_size: int = 50,
    category: Optional[HistoryCategory] = None,
    activity_type: Optional[ActivityType] = None,
    event_id: Optional[UUID] = None,
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None
) -> ActivityHistoryListResponse:
    """
    Get activity history for a specific user with optional filters.
    
    Args:
        db: Database session
        user_id: User UUID
        page: Page number (1-indexed)
        page_size: Records per page
        category: Filter by history category
        activity_type: Filter by activity type
        event_id: Filter by event
        from_date: Start date filter
        to_date: End date filter
    
    Returns:
        ActivityHistoryListResponse with items and pagination info
    """
    # Build query with filters
    query = select(ActivityHistory).where(ActivityHistory.user_id == user_id)
    
    if category:
        query = query.where(ActivityHistory.category == category)
    
    if activity_type:
        query = query.where(ActivityHistory.activity_type == activity_type)
    
    if event_id:
        query = query.where(ActivityHistory.event_id == event_id)
    
    if from_date:
        query = query.where(ActivityHistory.created_at >= from_date)
    
    if to_date:
        query = query.where(ActivityHistory.created_at <= to_date)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Apply pagination and ordering
    query = query.order_by(ActivityHistory.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    # Execute query
    result = await db.execute(query)
    records = result.scalars().all()
    
    # Convert to response models
    items = [ActivityHistoryRead.model_validate(record) for record in records]
    
    return ActivityHistoryListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size
    )


async def create_history_record(
    db: AsyncSession,
    user_id: UUID,
    category: HistoryCategory,
    activity_type: ActivityType,
    title: str,
    description: str,
    event_id: Optional[UUID] = None,
    attendance_id: Optional[UUID] = None,
    extra_data: Optional[dict] = None
) -> ActivityHistory:
    """
    Create a new activity history record.
    
    This is called by other services when events occur that should be recorded.
    """
    record = ActivityHistory(
        user_id=user_id,
        event_id=event_id,
        attendance_id=attendance_id,
        category=category,
        activity_type=activity_type,
        title=title,
        description=description,
        extra_data=extra_data
    )
    
    db.add(record)
    await db.commit()
    await db.refresh(record)
    
    return record
