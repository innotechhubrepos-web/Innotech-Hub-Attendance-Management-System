"""Presence service - record and track presence events."""

from uuid import UUID
from typing import List, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException

from app.models.presence_event import PresenceEvent, PresenceEventType, PresenceStatus
from app.models.attendance import AttendanceRecord
from app.models.session import Session
from app.services import boundary_service


async def record_presence_event(
    db: AsyncSession,
    attendance_id: UUID,
    event_type: str,
    lat: float,
    lng: float,
    accuracy: float,
    provider: str,
    captured_at: Optional[datetime],
    inside_boundary: bool,
    status: str
) -> PresenceEvent:
    """Record a presence event."""
    
    event = PresenceEvent(
        attendance_id=attendance_id,
        event_type=PresenceEventType[event_type],
        latitude=lat,
        longitude=lng,
        accuracy=accuracy,
        provider=provider,
        captured_at=captured_at,
        inside_boundary=inside_boundary,
        status=PresenceStatus[status] if status else None
    )
    
    db.add(event)
    await db.commit()
    await db.refresh(event)
    
    return event


async def submit_location_update(
    attendance_id: UUID,
    lat: float,
    lng: float,
    accuracy: float,
    provider: str,
    captured_at: Optional[str],
    db: AsyncSession
) -> dict:
    """Submit location update and determine status."""
    
    # Parse captured_at if provided
    captured_datetime = None
    if captured_at:
        try:
            captured_datetime = datetime.fromisoformat(captured_at.replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            # If parsing fails, use current time
            captured_datetime = datetime.utcnow()
    
    # Get attendance record and session
    result = await db.execute(
        select(AttendanceRecord).where(AttendanceRecord.id == attendance_id)
    )
    attendance = result.scalar_one_or_none()
    
    if not attendance:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "Attendance record not found"})
    
    # Get session
    result = await db.execute(
        select(Session).where(Session.id == attendance.session_id)
    )
    session = result.scalar_one_or_none()
    
    # Check if inside boundary
    if session.boundary_type.value == "GEOJSON":
        inside = boundary_service.point_in_geojson(lat, lng, session.geojson)
    else:
        inside = boundary_service.point_in_captured_points(lat, lng, session.captured_points)
    
    # Determine status and notification type
    was_inside = True  # Assume was inside before this update
    notification_type = None
    notification_title = None
    notification_message = None
    
    # Try to determine previous state from last event (non-blocking)
    try:
        result = await db.execute(
            select(PresenceEvent)
            .where(PresenceEvent.attendance_id == attendance_id)
            .order_by(PresenceEvent.recorded_at.desc())
            .limit(1)
        )
        last_event = result.scalar_one_or_none()
        if last_event:
            was_inside = last_event.inside_boundary
    except Exception:
        # If query fails, default to assuming was_inside=True
        pass
    
    if inside:
        status = PresenceStatus.ACTIVE
        event_type = PresenceEventType.LOCATION_UPDATE
        # Check if returned (was outside, now inside)
        if not was_inside:
            notification_type = "RETURNED"
            notification_title = "Welcome Back!"
            notification_message = "You have returned to the event venue"
    else:
        status = PresenceStatus.OUTSIDE
        event_type = PresenceEventType.LEFT
        # Check if left (was inside, now outside) — This is a policy violation
        if was_inside:
            notification_type = "LEFT_BOUNDARY"
            notification_title = "Left Event Boundary"
            notification_message = "You have left the event venue"
            # Create BLOCK_APPLIED for unauthorized boundary exit (non-blocking)
            should_create_block = True
        else:
            should_create_block = False
    
    # Initialize block creation flag for other branches
    if inside or not was_inside:
        should_create_block = False
    
    # Record event
    await record_presence_event(
        db=db,
        attendance_id=attendance_id,
        event_type=event_type.value,
        lat=lat,
        lng=lng,
        accuracy=accuracy,
        provider=provider,
        captured_at=captured_datetime,
        inside_boundary=inside,
        status=status.value
    )
    
    # Create notification for LEFT_BOUNDARY or RETURNED (non-blocking)
    if notification_type:
        try:
            from app.services.notification_service import NotificationService
            from app.models.notification import NotificationType
            notification_service = NotificationService(db)
            await notification_service.create_notification(
                user_id=attendance.member_id,
                notification_type=NotificationType[notification_type],
                title=notification_title,
                message=notification_message,
                attendance_id=attendance_id
            )
        except Exception as e:
            # Log notification creation failure but don't fail the location update
            import logging
            logging.warning(f"Failed to create {notification_type} notification: {str(e)}")
    
    # Create block for unauthorized boundary exit (non-blocking)
    if should_create_block:
        try:
            from app.services.block_service import BlockService
            block_service = BlockService(db)
            await block_service.create_block(
                volunteer_id=attendance.member_id,
                reason="Unauthorized venue exit",
                description="Left event boundary without admin approval during active session",
                blocked_events=3,
                created_by=None  # System-initiated
            )
            # Create BLOCK_APPLIED notification
            try:
                from app.services.notification_service import NotificationService
                from app.models.notification import NotificationType
                notification_service = NotificationService(db)
                await notification_service.create_notification(
                    user_id=attendance.member_id,
                    notification_type=NotificationType.BLOCK_APPLIED,
                    title="Participation Blocked",
                    message="You have been blocked from participation due to unauthorized venue exit",
                    attendance_id=attendance_id
                )
            except Exception as e:
                import logging
                logging.warning(f"Failed to create BLOCK_APPLIED notification: {str(e)}")
        except Exception as e:
            # Log block creation failure but don't fail the location update
            import logging
            logging.warning(f"Failed to create block for unauthorized exit: {str(e)}")
    
    return {
        "status": status.value,
        "inside_boundary": inside
    }


async def get_presence_timeline(attendance_id: UUID, db: AsyncSession) -> List[PresenceEvent]:
    """Get presence timeline for an attendance record."""
    result = await db.execute(
        select(PresenceEvent).where(PresenceEvent.attendance_id == attendance_id).order_by(PresenceEvent.recorded_at)
    )
    return result.scalars().all()


async def list_presence_events(
    session_id: Optional[UUID],
    member_id: Optional[UUID],
    db: AsyncSession
) -> List[PresenceEvent]:
    """
    List presence events with optional filters.
    
    Args:
        session_id: Filter by session (event_id in frontend terminology)
        member_id: Filter by member (volunteer_id in frontend terminology)
        db: Database session
        
    Returns:
        List of presence events
    """
    query = select(PresenceEvent)
    
    if session_id:
        # Join through attendance records to filter by session
        query = query.join(AttendanceRecord).where(AttendanceRecord.session_id == session_id)
    
    if member_id:
        # Join through attendance records to filter by member
        query = query.join(AttendanceRecord).where(AttendanceRecord.member_id == member_id)
    
    query = query.order_by(PresenceEvent.recorded_at.desc())
    
    result = await db.execute(query)
    return result.scalars().all()
