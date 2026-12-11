"""Live status service for real-time attendance monitoring."""

from uuid import UUID
from typing import Dict, List
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.session import Session
from app.models.attendance import AttendanceRecord
from app.models.presence_event import PresenceEvent, PresenceStatus
from app.models.user import User


async def get_session_live_status(session_id: UUID, db: AsyncSession) -> Dict:
    """
    Get real-time attendance status for a session.
    
    Returns:
        Dictionary with session info and list of member statuses
    """
    # Get session
    result = await db.execute(
        select(Session).where(Session.id == session_id)
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Session not found"}
        )
    
    # Get all attendance records for this session
    result = await db.execute(
        select(AttendanceRecord)
        .where(AttendanceRecord.session_id == session_id)
        .order_by(AttendanceRecord.check_in_time)
    )
    attendance_records = result.scalars().all()
    
    # Build member status list
    members = []
    currently_inside = 0
    currently_outside = 0
    checked_out_count = 0
    
    for attendance in attendance_records:
        # Get member info
        member_result = await db.execute(
            select(User).where(User.id == attendance.member_id)
        )
        member = member_result.scalar_one()
        
        # Get latest presence event
        latest_event_result = await db.execute(
            select(PresenceEvent)
            .where(PresenceEvent.attendance_id == attendance.id)
            .order_by(PresenceEvent.recorded_at.desc())
            .limit(1)
        )
        latest_event = latest_event_result.scalar_one_or_none()
        
        # Determine current status and location
        if attendance.checked_out:
            current_status = "CHECKED_OUT"
            inside_boundary = False
            checked_out_count += 1
        elif latest_event:
            current_status = latest_event.status.value if latest_event.status else "ACTIVE"
            inside_boundary = latest_event.inside_boundary
            
            if inside_boundary:
                currently_inside += 1
            else:
                currently_outside += 1
        else:
            # No presence events yet (just checked in)
            current_status = "ACTIVE"
            inside_boundary = True
            currently_inside += 1
        
        last_location_update = latest_event.recorded_at if latest_event else None
        
        members.append({
            "attendance_id": attendance.id,
            "member_id": attendance.member_id,
            "member_name": member.full_name,
            "check_in_time": attendance.check_in_time,
            "check_out_time": attendance.check_out_time,
            "current_status": current_status,
            "inside_boundary": inside_boundary,
            "last_location_update": last_location_update,
            "attendance_duration_minutes": attendance.attendance_duration_minutes,
            "outside_duration_minutes": attendance.outside_duration_minutes,
            "checked_out": attendance.checked_out
        })
    
    return {
        "session_id": session.id,
        "session_title": session.title,
        "session_status": session.status.value,
        "total_checked_in": len(attendance_records),
        "currently_inside": currently_inside,
        "currently_outside": currently_outside,
        "checked_out_count": checked_out_count,
        "members": members,
        "last_updated": datetime.utcnow()
    }
