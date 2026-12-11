"""Schemas for attendance photo upload."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class AttendancePhotoUploadResponse(BaseModel):
    """Response after uploading an attendance photo."""
    
    photo_reference: str = Field(..., description="Photo reference/path for use in CHECK_IN synchronization")
    upload_id: UUID = Field(..., description="Upload tracking ID")
    uploaded_at: datetime = Field(..., description="Upload timestamp")
    
    model_config = {"from_attributes": True}
