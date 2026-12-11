"""Review schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from uuid import UUID


class ReviewVerify(BaseModel):
    """Schema for verifying an activity."""
    remarks: Optional[str] = Field(None, description="Optional verification remarks")


class ReviewNeedsChanges(BaseModel):
    """Schema for requesting changes to an activity."""
    remarks: str = Field(..., min_length=1, description="Mandatory remarks explaining required changes")


class PendingReviewItem(BaseModel):
    """Schema for a pending review item in the queue."""
    assignment_id: UUID
    activity_title: str
    member_name: str
    submitted_at: datetime
    priority: str = "NORMAL"
    
    class Config:
        from_attributes = True


class ReviewHistoryItem(BaseModel):
    """Schema for a completed review in history."""
    assignment_id: UUID
    member_name: str
    review_status: str
    reviewed_at: datetime
    reviewer_name: Optional[str] = None
    
    class Config:
        from_attributes = True


class ReviewDetailsRead(BaseModel):
    """Schema for detailed review information."""
    assignment_id: UUID
    activity: dict
    progress_updates: list
    evidence: list
    submitted_at: Optional[datetime]
    
    class Config:
        from_attributes = True
