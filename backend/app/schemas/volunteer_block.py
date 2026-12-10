"""Schemas for Volunteer Block API endpoints."""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from uuid import UUID


class BlockRead(BaseModel):
    """Block response for GET /blocks/{blockId}."""
    id: UUID = Field(..., description="Block ID")
    volunteer_id: UUID = Field(..., description="Volunteer user ID")
    status: str = Field(..., description="Block status (ACTIVE, COMPLETED, REMOVED)")
    reason: str = Field(..., description="Reason for block")
    blocked_events_remaining: int = Field(..., description="Number of events remaining in block")
    created_at: datetime = Field(..., description="When block was created")


class BlockStatusResponse(BaseModel):
    """Block status response for GET /blocks/me."""
    status: str = Field(..., description="Block status (ACTIVE, COMPLETED, REMOVED)")
    blocked_events_remaining: int = Field(..., description="Number of events remaining in block")
    reason: str = Field(..., description="Reason for block")
    blocked_since: datetime = Field(..., description="When block was created")


class BlockListItem(BaseModel):
    """Block item for GET /blocks list response."""
    id: UUID = Field(..., description="Block ID")
    volunteer_id: UUID = Field(..., description="Volunteer user ID")
    status: str = Field(..., description="Block status")
    reason: str = Field(..., description="Reason for block")
    blocked_events_remaining: int = Field(..., description="Remaining block count")
    created_at: datetime = Field(..., description="When block was created")


class RemoveBlockRequest(BaseModel):
    """Request body for POST /blocks/{blockId}/remove."""
    reason: str = Field(..., min_length=1, max_length=255, description="Reason for removing block")
