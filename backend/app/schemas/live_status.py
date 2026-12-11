"""Live status schemas for real-time attendance monitoring."""

from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import datetime
from uuid import UUID


class MemberLiveStatus(BaseModel):
    """Individual member's live attendance status."""
    model_config = ConfigDict(from_attributes=True)
    
    attendance_id: UUID
    member_id: UUID
    member_name: str
    check_in_time: datetime
    check_out_time: Optional[datetime]
    current_status: str  # ACTIVE, OUTSIDE, LEFT, RETURNED, CHECKED_OUT
    inside_boundary: bool
    last_location_update: Optional[datetime]
    attendance_duration_minutes: Optional[int]
    outside_duration_minutes: Optional[int]
    checked_out: bool


class SessionLiveStatus(BaseModel):
    """Live attendance status for entire session."""
    session_id: UUID
    session_title: str
    session_status: str
    total_checked_in: int
    currently_inside: int
    currently_outside: int
    checked_out_count: int
    members: List[MemberLiveStatus]
    last_updated: datetime
