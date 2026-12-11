"""Activity Template API endpoints."""

from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import require_admin
from app.models.user import User
from app.services import template_service
from app.schemas.template import (
    TemplateCreate,
    TemplateUpdate,
    TemplateRead,
    TemplateDetail,
    TemplateApply
)


router = APIRouter(prefix="/activity-templates", tags=["templates"])


@router.post("", status_code=201)
async def create_template(
    template_data: TemplateCreate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new activity template.
    
    Only administrators can create templates.
    """
    template = await template_service.create_template(
        db=db,
        data=template_data,
        admin_id=current_user.id
    )
    
    return {
        "success": True,
        "message": "Activity template created successfully.",
        "data": {
            "template_id": template.id
        }
    }


@router.get("")
async def get_templates(
    event_type: Optional[str] = Query(None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all activity templates with optional filters.
    
    Only administrators can access templates.
    """
    from sqlalchemy.orm import selectinload
    from sqlalchemy import select
    from app.models.activity_template import ActivityTemplate
    
    # Build query with eager loading of items
    query = select(ActivityTemplate).options(selectinload(ActivityTemplate.items))
    
    if event_type:
        query = query.where(ActivityTemplate.event_type == event_type)
    
    query = query.order_by(ActivityTemplate.event_type, ActivityTemplate.name)
    
    result = await db.execute(query)
    templates = result.scalars().unique().all()
    
    # Format for API contract response
    items = [
        {
            "template_id": t.id,
            "name": t.name,
            "event_type": t.event_type,
            "activities": len(t.items),
            "created_at": t.created_at
        }
        for t in templates
    ]
    
    return {
        "success": True,
        "message": "Activity templates retrieved successfully.",
        "data": {
            "items": items
        }
    }


@router.get("/{template_id}")
async def get_template(
    template_id: UUID,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Get complete template details including all items.
    
    Only administrators can access template details.
    """
    template = await template_service.get_template(db, template_id)
    
    # Format for API contract response
    activities = [
        {
            "title": item.title,
            "description": item.description,
            "category": item.category,
            "priority": item.priority
        }
        for item in sorted(template.items, key=lambda x: x.display_order)
    ]
    
    return {
        "success": True,
        "message": "Activity template retrieved successfully.",
        "data": {
            "template_id": template.id,
            "name": template.name,
            "event_type": template.event_type,
            "activities": activities
        }
    }


@router.patch("/{template_id}")
async def update_template(
    template_id: UUID,
    template_data: TemplateUpdate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Update an existing activity template.
    
    Only administrators can update templates.
    Updating a template does not modify activities already created from it.
    """
    await template_service.update_template(
        db=db,
        template_id=template_id,
        data=template_data,
        admin_id=current_user.id
    )
    
    return {
        "success": True,
        "message": "Activity template updated successfully."
    }


@router.delete("/{template_id}")
async def delete_template(
    template_id: UUID,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete an activity template.
    
    Only administrators can delete templates.
    Deleted templates do not affect activities previously created from them.
    """
    await template_service.delete_template(
        db=db,
        template_id=template_id,
        admin_id=current_user.id
    )
    
    return {
        "success": True,
        "message": "Activity template deleted successfully."
    }


@router.post("/{template_id}/apply", status_code=201)
async def apply_template(
    template_id: UUID,
    apply_data: TemplateApply,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Apply a template to generate draft activities.
    
    Only administrators can apply templates.
    Activities are created as DRAFT status.
    """
    activities = await template_service.apply_template(
        db=db,
        template_id=template_id,
        admin_id=current_user.id,
        event_id=apply_data.event_id
    )
    
    return {
        "success": True,
        "message": "Activity template applied successfully.",
        "data": {
            "activities_created": len(activities)
        }
    }
