"""Progress update schemas."""

from datetime import datetime
from uuid import UUID
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class ProgressCreate(BaseModel):
    """Schema for creating a progress update."""
    title: str = Field(..., min_length=1, max_length=255, description="Progress update title")
    description: str = Field(..., min_length=1, description="Progress update description")


class ProgressRead(BaseModel):
    """Schema for reading a progress update."""
    progress_id: UUID
    title: str
    description: str
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class EvidenceItem(BaseModel):
    """Schema for evidence item in progress timeline."""
    id: UUID
    url: str
    captured_at: datetime
    duration_seconds: Optional[int] = None
    
    model_config = ConfigDict(from_attributes=True)


class ProgressTimelineItem(BaseModel):
    """Schema for progress timeline item with evidence."""
    progress_id: UUID
    title: str
    description: str
    created_at: datetime
    photos: list[EvidenceItem] = []
    videos: list[EvidenceItem] = []
    
    model_config = ConfigDict(from_attributes=True)
