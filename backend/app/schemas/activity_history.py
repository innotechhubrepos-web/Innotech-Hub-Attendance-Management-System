"""Schemas for Activity History API."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from uuid import UUID

from app.models.activity_history import HistoryCategory, ActivityType


class ActivityHistoryRead(BaseModel):
    """Activity history record response."""
    id: UUID
    user_id: UUID
    event_id: Optional[UUID]
    attendance_id: Optional[UUID]
    category: HistoryCategory
    activity_type: ActivityType
    title: str
    description: str
    extra_data: Optional[dict]
    created_at: datetime

    model_config = {"from_attributes": True}


class ActivityHistoryListResponse(BaseModel):
    """Paginated activity history list response."""
    items: list[ActivityHistoryRead]
    total: int
    page: int
    page_size: int
