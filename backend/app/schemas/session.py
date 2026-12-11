from pydantic import BaseModel, Field, model_validator, ConfigDict
from typing import Optional, Literal, List, Dict, Union
from datetime import datetime
from datetime import date as date_type
from uuid import UUID


class SessionCreate(BaseModel):
    """Session creation schema with boundary fields (NO RADIUS)."""
    title: str = Field(..., min_length=1, max_length=255, description="Session title")
    purpose: Optional[str] = Field(None, description="Session purpose/description")
    date: date_type = Field(..., description="Session date")
    start_time: datetime = Field(..., description="Session start time (ISO 8601)")
    end_time: datetime = Field(..., description="Session end time (ISO 8601)")
    grace_period_minutes: int = Field(default=10, ge=0, description="Grace period in minutes")
    
    # Boundary configuration (NO RADIUS)
    boundary_type: Literal["GEOJSON", "CAPTURED_POINTS"] = Field(..., description="Boundary type")
    boundary: Union[Dict, List] = Field(..., description="Boundary definition (dict for GEOJSON, list for CAPTURED_POINTS)")
    
    # Phase 2 presence monitoring config
    gps_update_interval: int = Field(default=15, gt=0, description="GPS update interval in seconds")
    outside_grace_period: int = Field(default=15, ge=0, description="Grace period before marking as LEFT")
    auto_timeout_minutes: int = Field(default=30, gt=0, description="Auto timeout after session ends")
    
    @model_validator(mode='after')
    def validate_time_range(self) -> 'SessionCreate':
        """Ensure end_time is after start_time."""
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class SessionRead(BaseModel):
    """Session read schema."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    title: str
    purpose: Optional[str]
    date: date_type
    start_time: datetime
    end_time: datetime
    grace_period_minutes: int
    boundary_type: str
    geojson: dict  # Always GeoJSON
    captured_points: Optional[list]
    gps_update_interval: int
    outside_grace_period: int
    auto_timeout_minutes: int
    status: str
    created_by: UUID
    created_at: datetime


class SessionListItem(BaseModel):
    """Session list item (summary view)."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    title: str
    status: str
    date: date_type
    start_time: datetime
    end_time: datetime


class SessionDetailRead(SessionRead):
    """Session detail with attendance records."""
    attendance_records: List["AttendanceRecordInSession"] = []


class AttendanceRecordInSession(BaseModel):
    """Attendance record nested in session detail."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    member_id: UUID
    member_name: str = Field(default="Unknown")
    check_in_time: datetime
    distance_meters: float
    gps_accuracy_meters: float
    final_status: str
    current_presence_status: Optional[str] = None
    last_location_update: Optional[datetime] = None
    
    @model_validator(mode='before')
    @classmethod
    def extract_member_name(cls, data):
        """Extract member_name from the member relationship."""
        if isinstance(data, dict):
            return data
        # If data is an ORM model instance
        if hasattr(data, 'member') and data.member:
            # Create a dict with all attributes
            result = {
                'id': data.id,
                'member_id': data.member_id,
                'member_name': data.member.full_name,
                'check_in_time': data.check_in_time,
                'distance_meters': data.distance_meters,
                'gps_accuracy_meters': data.gps_accuracy_meters,
                'final_status': data.final_status.value if hasattr(data.final_status, 'value') else data.final_status,
                'current_presence_status': None,
                'last_location_update': None,
            }
            return result
        return data


# Update forward reference
SessionDetailRead.model_rebuild()
