"""Presence monitoring API routes."""

from uuid import UUID
from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, require_member
from app.schemas.presence import PresenceLocationCreate, PresenceLocationResponse, PresenceTimelineResponse, PresenceEventRead
from app.services import presence_service

router = APIRouter()


@router.get("", response_model=List[PresenceEventRead])
async def list_presence_events(
    event_id: Optional[UUID] = Query(None, description="Filter by session ID"),
    volunteer_id: Optional[UUID] = Query(None, description="Filter by member ID"),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List presence events with optional filters."""
    events = await presence_service.list_presence_events(
        session_id=event_id,
        member_id=volunteer_id,
        db=db
    )
    return events


@router.post("/location", response_model=PresenceLocationResponse)
async def submit_location(
    data: PresenceLocationCreate,
    current_user = Depends(require_member),
    db: AsyncSession = Depends(get_db)
):
    """Submit GPS location update."""
    result = await presence_service.submit_location_update(
        attendance_id=data.attendance_id,
        lat=data.latitude,
        lng=data.longitude,
        accuracy=data.accuracy,
        provider=data.provider,
        captured_at=data.captured_at,
        db=db
    )
    return {
        "success": True,
        "message": "Location received.",
        "data": result
    }


@router.get("/{attendance_id}", response_model=PresenceTimelineResponse)
async def get_presence_timeline(
    attendance_id: UUID,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get presence timeline."""
    from sqlalchemy import select
    from app.models.attendance import AttendanceRecord
    
    events = await presence_service.get_presence_timeline(attendance_id, db)
    
    # Get attendance record to get member_id and session_id
    member_id = None
    session_id = None
    if events:
        result = await db.execute(
            select(AttendanceRecord).where(AttendanceRecord.id == attendance_id)
        )
        attendance = result.scalar_one_or_none()
        if attendance:
            member_id = attendance.member_id
            session_id = attendance.session_id
    
    return {
        "attendance_id": attendance_id,
        "member_id": member_id,
        "session_id": session_id,
        "events": events,
        "current_status": events[-1].status.value if events else None,
        "last_update": events[-1].recorded_at if events else None
    }
