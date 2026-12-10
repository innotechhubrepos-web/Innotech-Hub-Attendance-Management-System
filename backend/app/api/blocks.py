"""Blocks API routes - Volunteer participation restrictions."""

from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.models.user import User
from app.services.block_service import BlockService
from app.schemas.volunteer_block import BlockStatusResponse, BlockRead, BlockListItem, RemoveBlockRequest

router = APIRouter()


@router.get("/me")
async def get_current_user_block_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get the authenticated member's current block status.
    
    Per API_contract.md: Returns current block status if volunteer has ACTIVE block.
    If no ACTIVE block, returns empty/no-block response.
    """
    service = BlockService(db)
    
    block = await service.get_user_active_block(current_user.id)
    
    if not block:
        # No active block
        return {
            "success": True,
            "message": "Block status retrieved successfully.",
            "data": {
                "status": None,
                "blocked_events_remaining": None,
                "reason": None,
                "blocked_since": None
            }
        }
    
    return {
        "success": True,
        "message": "Block status retrieved successfully.",
        "data": {
            "status": block.status.value,
            "blocked_events_remaining": block.blocked_events_remaining,
            "reason": block.reason,
            "blocked_since": block.created_at.isoformat()
        }
    }


@router.get("")
async def list_blocks(
    status: Optional[str] = Query(None, description="Filter by status (ACTIVE, COMPLETED, REMOVED)"),
    volunteer_id: Optional[UUID] = Query(None, description="Filter by volunteer ID"),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    List volunteer blocks.
    
    Per API_contract.md: Admin-only endpoint to list all blocks with optional filters.
    """
    service = BlockService(db)
    
    # Parse status filter
    status_filter = None
    if status:
        try:
            from app.models.volunteer_block import BlockStatus
            status_filter = BlockStatus(status.upper())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "INVALID_STATUS",
                    "message": "Status must be ACTIVE, COMPLETED, or REMOVED"
                }
            )
    
    blocks = await service.list_blocks(
        status_filter=status_filter,
        volunteer_id=volunteer_id
    )
    
    items = [
        {
            "id": str(block.id),
            "volunteer_id": str(block.volunteer_id),
            "status": block.status.value,
            "reason": block.reason,
            "blocked_events_remaining": block.blocked_events_remaining,
            "created_at": block.created_at.isoformat()
        }
        for block in blocks
    ]
    
    return {
        "success": True,
        "message": "Blocks retrieved successfully.",
        "data": items
    }


@router.get("/{block_id}")
async def get_block(
    block_id: UUID,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Get block details by ID.
    
    Per API_contract.md: Returns complete block details.
    """
    service = BlockService(db)
    
    block = await service.get_block(block_id)
    
    if not block:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "BLOCK_NOT_FOUND",
                "message": "Block not found"
            }
        )
    
    return {
        "success": True,
        "message": "Block retrieved successfully.",
        "data": {
            "id": str(block.id),
            "volunteer_id": str(block.volunteer_id),
            "status": block.status.value,
            "reason": block.reason,
            "description": block.description,
            "blocked_events_remaining": block.blocked_events_remaining,
            "created_at": block.created_at.isoformat(),
            "created_by": str(block.created_by) if block.created_by else None,
            "removed_at": block.removed_at.isoformat() if block.removed_at else None,
            "removed_by": str(block.removed_by) if block.removed_by else None,
            "removal_reason": block.removal_reason
        }
    }


@router.post("/{block_id}/remove")
async def remove_block(
    block_id: UUID,
    request: RemoveBlockRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Remove an active volunteer block.
    
    Per API_contract.md: Administrators may remove a block at any time.
    Changes status to REMOVED and triggers BLOCK_REMOVED notification.
    """
    service = BlockService(db)
    
    try:
        block = await service.remove_block(
            block_id=block_id,
            removed_by=current_user.id,
            removal_reason=request.reason
        )
    except HTTPException:
        raise
    
    # Create BLOCK_REMOVED notification (non-blocking)
    try:
        from app.services.notification_service import NotificationService
        from app.models.notification import NotificationType
        notification_service = NotificationService(db)
        await notification_service.create_notification(
            user_id=block.volunteer_id,
            notification_type=NotificationType.BLOCK_REMOVED,
            title="Participation Restriction Removed",
            message=f"Your participation restriction has been removed. Reason: {request.reason}"
        )
    except Exception as e:
        # Log notification creation failure but don't fail the removal
        import logging
        logging.warning(f"Failed to create BLOCK_REMOVED notification: {str(e)}")
    
    return {
        "success": True,
        "message": "Volunteer block removed successfully."
    }

