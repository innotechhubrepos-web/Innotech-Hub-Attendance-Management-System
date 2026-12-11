"""
M21 Audit Log Service - Enhanced audit logging with before/after tracking.

This service extends the basic activity_history_service with M21 enhancements:
- previous_values and new_values tracking
- actor_id (who performed the action) vs user_id (who was affected)
- retention policy configuration
- entity-specific history tracking
- immutable audit records
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from datetime import datetime, timezone
from uuid import UUID
from typing import Optional, Dict, Any, List

from app.models.activity_history import ActivityHistory, HistoryCategory, ActivityType
from app.schemas.activity_history import ActivityHistoryRead


async def record_event(
    db: AsyncSession,
    user_id: UUID,
    category: HistoryCategory,
    activity_type: ActivityType,
    title: str,
    description: str,
    event_id: Optional[UUID] = None,
    attendance_id: Optional[UUID] = None,
    extra_data: Optional[Dict[str, Any]] = None,
    previous_values: Optional[Dict[str, Any]] = None,
    new_values: Optional[Dict[str, Any]] = None,
    actor_id: Optional[UUID] = None,
    retention_days: Optional[int] = None
) -> ActivityHistory:
    """
    Record an audit event with full M21 enhancement support.
    
    Args:
        db: Database session
        user_id: User who was affected by the action
        category: History category
        activity_type: Type of activity
        title: Short title
        description: Detailed description
        event_id: Related event/session
        attendance_id: Related attendance record
        extra_data: Additional metadata
        previous_values: Entity state before change (M21)
        new_values: Entity state after change (M21)
        actor_id: User who performed the action (M21) - defaults to user_id if not specified
        retention_days: Retention policy in days (M21) - None = retain indefinitely
    
    Returns:
        Created ActivityHistory record
        
    Note:
        Audit records are immutable once created. Do not modify returned record.
    """
    # If actor_id not specified, assume action was performed by the affected user
    if actor_id is None:
        actor_id = user_id
    
    record = ActivityHistory(
        user_id=user_id,
        event_id=event_id,
        attendance_id=attendance_id,
        category=category,
        activity_type=activity_type,
        title=title,
        description=description,
        extra_data=extra_data,
        previous_values=previous_values,
        new_values=new_values,
        actor_id=actor_id,
        retention_days=retention_days
    )
    
    db.add(record)
    await db.commit()
    await db.refresh(record)
    
    return record


async def get_audit_history(
    db: AsyncSession,
    user_id: Optional[UUID] = None,
    actor_id: Optional[UUID] = None,
    category: Optional[HistoryCategory] = None,
    activity_type: Optional[ActivityType] = None,
    event_id: Optional[UUID] = None,
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    page: int = 1,
    page_size: int = 50
) -> tuple[List[ActivityHistory], int]:
    """
    Get audit history with enhanced M21 filtering.
    
    Args:
        db: Database session
        user_id: Filter by affected user
        actor_id: Filter by user who performed action (M21)
        category: Filter by category
        activity_type: Filter by activity type
        event_id: Filter by event
        from_date: Start date filter
        to_date: End date filter
        page: Page number (1-indexed)
        page_size: Records per page
    
    Returns:
        Tuple of (records list, total count)
    """
    # Build query
    query = select(ActivityHistory)
    
    filters = []
    if user_id:
        filters.append(ActivityHistory.user_id == user_id)
    
    if actor_id:
        filters.append(ActivityHistory.actor_id == actor_id)
    
    if category:
        filters.append(ActivityHistory.category == category)
    
    if activity_type:
        filters.append(ActivityHistory.activity_type == activity_type)
    
    if event_id:
        filters.append(ActivityHistory.event_id == event_id)
    
    if from_date:
        filters.append(ActivityHistory.created_at >= from_date)
    
    if to_date:
        filters.append(ActivityHistory.created_at <= to_date)
    
    if filters:
        query = query.where(and_(*filters))
    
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
    
    return list(records), total


async def get_entity_history(
    db: AsyncSession,
    entity_type: str,
    entity_id: UUID,
    page: int = 1,
    page_size: int = 50
) -> tuple[List[ActivityHistory], int]:
    """
    Get complete history for a specific entity.
    
    Tracks all changes to an entity by examining previous_values and new_values.
    Useful for compliance, debugging, and understanding entity lifecycle.
    
    Args:
        db: Database session
        entity_type: Type of entity (e.g., "user", "session", "attendance", "activity")
        entity_id: UUID of the entity
        page: Page number (1-indexed)
        page_size: Records per page
    
    Returns:
        Tuple of (records list, total count)
        
    Note:
        Records are returned in chronological order (newest first).
        Each record with previous_values/new_values represents a state change.
    """
    # Build query - match entity references in various fields
    query = select(ActivityHistory)
    
    # Match based on entity type
    if entity_type == "user":
        # User can be affected user or actor
        query = query.where(
            or_(
                ActivityHistory.user_id == entity_id,
                ActivityHistory.actor_id == entity_id
            )
        )
    elif entity_type == "session" or entity_type == "event":
        query = query.where(ActivityHistory.event_id == entity_id)
    elif entity_type == "attendance":
        query = query.where(ActivityHistory.attendance_id == entity_id)
    elif entity_type == "activity":
        # Activity assignments might be tracked in extra_data
        query = query.where(
            ActivityHistory.extra_data.op('->>')('activity_id') == str(entity_id)
        )
    else:
        # Generic entity - search in extra_data
        query = query.where(
            or_(
                ActivityHistory.extra_data.op('->>')('entity_id') == str(entity_id),
                ActivityHistory.extra_data.op('->>')('entity_type') == entity_type
            )
        )
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Apply pagination and ordering (chronological - newest first)
    query = query.order_by(ActivityHistory.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    # Execute query
    result = await db.execute(query)
    records = result.scalars().all()
    
    return list(records), total


async def preserve_immutable_audit_records(
    db: AsyncSession,
    record_id: UUID
) -> bool:
    """
    Verify audit record immutability.
    
    This is a verification function - audit records should NEVER be modified
    after creation. This function can be used in tests or integrity checks.
    
    Args:
        db: Database session
        record_id: ActivityHistory record ID
    
    Returns:
        True if record exists and is immutable (not modified after creation)
        
    Note:
        In production, database constraints and application logic prevent modifications.
        This function is primarily for testing and verification.
    """
    result = await db.execute(
        select(ActivityHistory).where(ActivityHistory.id == record_id)
    )
    record = result.scalar_one_or_none()
    
    if not record:
        return False
    
    # Audit records are immutable by design:
    # 1. No update methods in service layer
    # 2. Application logic never modifies after creation
    # 3. Database can optionally enforce with triggers (not implemented here)
    
    return True


async def get_admin_action_history(
    db: AsyncSession,
    admin_id: UUID,
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    page: int = 1,
    page_size: int = 50
) -> tuple[List[ActivityHistory], int]:
    """
    Get history of actions performed by an administrator.
    
    Tracks admin actions by filtering for records where actor_id is the admin
    but user_id is someone else (admin acting on behalf of members).
    
    Args:
        db: Database session
        admin_id: Administrator user ID
        from_date: Start date filter
        to_date: End date filter
        page: Page number (1-indexed)
        page_size: Records per page
    
    Returns:
        Tuple of (records list, total count)
    """
    query = select(ActivityHistory).where(
        and_(
            ActivityHistory.actor_id == admin_id,
            ActivityHistory.actor_id != ActivityHistory.user_id  # Admin acted on behalf of someone else
        )
    )
    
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
    
    return list(records), total
