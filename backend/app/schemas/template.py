"""Activity Template schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from uuid import UUID


class TemplateItemCreate(BaseModel):
    """Schema for creating a template item."""
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    category: str = Field(..., min_length=1, max_length=100)
    priority: str = Field(default="MEDIUM", pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")
    display_order: int = Field(..., gt=0)


class TemplateItemRead(BaseModel):
    """Schema for reading a template item."""
    id: UUID
    title: str
    description: Optional[str]
    category: str
    priority: str
    display_order: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class TemplateCreate(BaseModel):
    """Schema for creating a template."""
    name: str = Field(..., min_length=1, max_length=255)
    event_type: str = Field(..., min_length=1, max_length=100)
    items: List[TemplateItemCreate] = Field(..., min_items=1)


class TemplateUpdate(BaseModel):
    """Schema for updating a template."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    event_type: Optional[str] = Field(None, min_length=1, max_length=100)
    items: Optional[List[TemplateItemCreate]] = Field(None, min_items=1)


class TemplateRead(BaseModel):
    """Schema for reading a template."""
    id: UUID
    name: str
    event_type: str
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class TemplateDetail(BaseModel):
    """Schema for reading template with items."""
    id: UUID
    name: str
    event_type: str
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    items: List[TemplateItemRead]
    
    class Config:
        from_attributes = True


class TemplateApply(BaseModel):
    """Schema for applying a template."""
    event_id: Optional[UUID] = Field(None, description="Optional event association for generated activities")
