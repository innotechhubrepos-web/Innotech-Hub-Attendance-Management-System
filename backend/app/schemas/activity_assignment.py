"""Activity assignment schemas."""

from datetime import datetime
from typing import List
from uuid import UUID
from pydantic import BaseModel, Field


class AssignmentCreate(BaseModel):
    """Schema for assigning activities to members."""
    member_ids: List[UUID] = Field(..., description="List of member IDs to assign")
    
    class Config:
        json_schema_extra = {
            "example": {
                "member_ids": [
                    "123e4567-e89b-12d3-a456-426614174000",
                    "123e4567-e89b-12d3-a456-426614174001"
                ]
            }
        }


class AssignmentRead(BaseModel):
    """Schema for reading assignment details (admin view)."""
    assignment_id: UUID
    member_id: UUID
    member_name: str
    status: str
    assigned_at: datetime
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "assignment_id": "123e4567-e89b-12d3-a456-426614174002",
                "member_id": "123e4567-e89b-12d3-a456-426614174000",
                "member_name": "Alice Johnson",
                "status": "ASSIGNED",
                "assigned_at": "2026-09-01T09:00:00Z"
            }
        }


class MyAssignmentItem(BaseModel):
    """Schema for member's assigned activity item."""
    assignment_id: UUID
    activity_id: UUID
    title: str
    priority: str
    status: str
    due_time: datetime | None = None
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "assignment_id": "123e4567-e89b-12d3-a456-426614174002",
                "activity_id": "123e4567-e89b-12d3-a456-426614174003",
                "title": "Stage Setup",
                "priority": "HIGH",
                "status": "ASSIGNED",
                "due_time": "2026-09-01T09:30:00Z"
            }
        }


class MyAssignmentsPaginated(BaseModel):
    """Paginated response for member's assignments."""
    items: List[MyAssignmentItem]
    pagination: dict
    
    class Config:
        json_schema_extra = {
            "example": {
                "items": [
                    {
                        "assignment_id": "123e4567-e89b-12d3-a456-426614174002",
                        "activity_id": "123e4567-e89b-12d3-a456-426614174003",
                        "title": "Stage Setup",
                        "priority": "HIGH",
                        "status": "ASSIGNED",
                        "due_time": "2026-09-01T09:30:00Z"
                    }
                ],
                "pagination": {
                    "page": 1,
                    "page_size": 20,
                    "total_records": 8,
                    "total_pages": 1
                }
            }
        }
