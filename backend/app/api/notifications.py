"""Notifications API routes - Phase 2 persistent read state."""

from uuid import UUID
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.notification import NotificationStatus, NotificationType
from app.services.notification_service import NotificationService

router = APIRouter()


def _serialize_notification(notification):
    """Convert Notification model to API response format."""
    return {
        "id": str(notification.id),
        "type": notification.type.value,
        "title": notification.title,
        "message": notification.message,
        "status": notification.status.value,
        "created_at": notification.created_at.isoformat(),
    }


@router.get("")
async def list_notifications(
    status: Optional[str] = Query(None, description="Filter by read/unread status (UNREAD or READ)"),
    type: Optional[str] = Query(None, description="Filter by notification type (e.g., BLOCK_APPLIED, CHECK_IN)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List notifications for the authenticated user.
    
    Per API_contract.md: Returns notifications filtered by optional status (UNREAD/READ) and type.
    Default returns both unread and read notifications of all types.
    """
    service = NotificationService(db)
    
    # Parse status filter
    status_filter = None
    if status:
        if status == "UNREAD":
            status_filter = NotificationStatus.UNREAD
        elif status == "READ":
            status_filter = NotificationStatus.READ
        else:
            raise HTTPException(
                status_code=400,
                detail={"code": "INVALID_STATUS", "message": "Status must be UNREAD or READ"}
            )
    
    # Parse type filter
    type_filter = None
    if type:
        try:
            type_filter = NotificationType(type)
        except ValueError:
            valid_types = [t.value for t in NotificationType]
            raise HTTPException(
                status_code=400,
                detail={"code": "INVALID_TYPE", "message": f"Type must be one of: {', '.join(valid_types)}"}
            )
    
    notifications = await service.get_notifications(
        user_id=current_user.id,
        status_filter=status_filter,
        type_filter=type_filter
    )
    
    items = [_serialize_notification(n) for n in notifications]
    
    return {
        "success": True,
        "message": "Notifications retrieved successfully.",
        "data": items
    }


@router.get("/{notification_id}")
async def get_notification(
    notification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Retrieve a single notification by ID.
    
    Per API_contract.md: Returns notification details if it belongs to the authenticated user.
    Authorization: User can only view their own notifications.
    """
    service = NotificationService(db)
    
    notification = await service.get_notification(notification_id, current_user.id)
    
    if not notification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Notification not found"}
        )
    
    return {
        "success": True,
        "message": "Notification retrieved successfully.",
        "data": _serialize_notification(notification)
    }


@router.patch("/{notification_id}/read")
async def mark_notification_read(
    notification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Mark a single notification as read.
    
    Per API_contract.md: Updates notification status to READ and persists read_at timestamp.
    Authorization: User can only mark their own notifications as read.
    """
    service = NotificationService(db)
    
    try:
        notification = await service.mark_as_read(notification_id, current_user.id)
    except HTTPException:
        raise
    
    return {
        "success": True,
        "message": "Notification marked as read."
    }


@router.patch("/read-all")
async def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Mark all unread notifications as read for the authenticated user.
    
    Per API_contract.md: Sets status to READ and read_at timestamp for all UNREAD notifications.
    """
    service = NotificationService(db)
    
    count = await service.mark_all_as_read(current_user.id)
    
    return {
        "success": True,
        "message": "All notifications marked as read."
    }
