"""Service for recording security and suspicious activity events."""
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Optional

from app.models.spoofing_event import SpoofingEvent


async def create_security_event(
    db: AsyncSession,
    user_id: UUID,
    detection_type: str,
    description: str,
    device_information: Optional[dict] = None,
    attendance_id: Optional[UUID] = None,
    event_id: Optional[UUID] = None,
    location_snapshot: Optional[dict] = None,
    confidence: Optional[float] = None
) -> SpoofingEvent:
    """
    Create a security event for suspicious activity detection.
    
    Per FR-93: Suspicious detection results shall be recorded as security events.
    Per FR-94: Security events shall retain sufficient information for authorized
              administrators to investigate the detected condition.
    
    Args:
        db: Database session
        user_id: User involved in the suspicious activity
        detection_type: Type of detection (e.g., UNAUTHORIZED_PHOTO_ACCESS)
        description: Human-readable description of the suspicious condition
        device_information: Optional device metadata (e.g., device_id from sync)
        attendance_id: Optional related attendance record
        event_id: Optional related event/session
        location_snapshot: Optional GPS information
        confidence: Optional detection confidence score
        
    Returns:
        Created SpoofingEvent record
    """
    event = SpoofingEvent(
        user_id=user_id,
        detection_type=detection_type,
        description=description,
        device_information=device_information,
        attendance_id=attendance_id,
        event_id=event_id,
        location_snapshot=location_snapshot,
        confidence=confidence
    )
    
    db.add(event)
    await db.flush()
    await db.refresh(event)
    
    return event
