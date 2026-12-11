from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Optional
from enum import Enum


class TicketStatus(str, Enum):
    """Emergency ticket status per API Contract."""
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
    RESOLVED = "RESOLVED"


class CreateTicketRequest(BaseModel):
    """POST /tickets request body."""
    attendance_id: str = Field(..., description="UUID of active attendance record")
    reason: str = Field(..., min_length=1, max_length=255, description="Brief reason for leaving")
    description: str = Field(..., min_length=1, max_length=100, description="Detailed explanation (max 100 chars)")
    
    @field_validator('description')
    @classmethod
    def validate_description_length(cls, v: str) -> str:
        if len(v) > 100:
            raise ValueError('Description must not exceed 100 characters')
        return v


class CreateTicketResponse(BaseModel):
    """POST /tickets response data."""
    ticket_id: str
    status: TicketStatus


class TicketRead(BaseModel):
    """Full ticket record returned by GET /tickets and GET /tickets/{id}."""
    id: str
    attendance_id: str
    user_id: str
    event_id: str
    volunteer_name: Optional[str] = None  # Joined from User
    reason: str
    description: str
    status: TicketStatus
    admin_notes: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class ApproveTicketRequest(BaseModel):
    """POST /tickets/{id}/approve optional body."""
    admin_notes: Optional[str] = Field(None, description="Optional notes from admin")


class RejectTicketRequest(BaseModel):
    """POST /tickets/{id}/reject body."""
    admin_notes: str = Field(..., min_length=1, description="Required reason for rejection")
