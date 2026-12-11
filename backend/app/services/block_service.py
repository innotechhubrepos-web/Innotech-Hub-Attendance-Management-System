"""Service for managing volunteer blocks and participation restrictions."""

from uuid import UUID
from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from fastapi import HTTPException, status

from app.models.volunteer_block import VolunteerBlock, BlockStatus
from app.models.user import User


class BlockService:
    """Service for block operations with notification integration."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_user_active_block(self, volunteer_id: UUID) -> Optional[VolunteerBlock]:
        """
        Get active block for a volunteer.
        
        Args:
            volunteer_id: User ID of volunteer
            
        Returns:
            VolunteerBlock if ACTIVE block exists, None otherwise
        """
        result = await self.db.execute(
            select(VolunteerBlock).where(
                and_(
                    VolunteerBlock.volunteer_id == volunteer_id,
                    VolunteerBlock.status == BlockStatus.ACTIVE
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def get_block(self, block_id: UUID) -> Optional[VolunteerBlock]:
        """
        Get a block by ID.
        
        Args:
            block_id: Block ID
            
        Returns:
            VolunteerBlock or None if not found
        """
        result = await self.db.execute(
            select(VolunteerBlock).where(VolunteerBlock.id == block_id)
        )
        return result.scalar_one_or_none()
    
    async def list_blocks(
        self,
        status_filter: Optional[BlockStatus] = None,
        volunteer_id: Optional[UUID] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[VolunteerBlock]:
        """
        List volunteer blocks with optional filters.
        
        Args:
            status_filter: Optional status filter (ACTIVE, COMPLETED, REMOVED)
            volunteer_id: Optional filter by specific volunteer
            limit: Maximum results
            offset: Pagination offset
            
        Returns:
            List of VolunteerBlock objects
        """
        query = select(VolunteerBlock)
        
        if status_filter is not None:
            query = query.where(VolunteerBlock.status == status_filter)
        
        if volunteer_id is not None:
            query = query.where(VolunteerBlock.volunteer_id == volunteer_id)
        
        # Order by most recent first
        query = query.order_by(VolunteerBlock.created_at.desc()).offset(offset).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def create_block(
        self,
        volunteer_id: UUID,
        reason: str,
        description: Optional[str] = None,
        blocked_events: int = 3,
        created_by: Optional[UUID] = None
    ) -> VolunteerBlock:
        """
        Create a new volunteer block.
        
        Per API Contract:
        - Only one ACTIVE block per volunteer
        - Default duration is 3 events
        
        Args:
            volunteer_id: Volunteer to block
            reason: Reason for block (required)
            description: Additional details (optional)
            blocked_events: Number of events to block (default 3)
            created_by: Admin user ID who created block (optional)
            
        Returns:
            Created VolunteerBlock
            
        Raises:
            HTTPException 409: Volunteer already has ACTIVE block
        """
        # Check for existing ACTIVE block
        existing = await self.get_user_active_block(volunteer_id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "ACTIVE_BLOCK_EXISTS",
                    "message": "Volunteer already has an active block"
                }
            )
        
        # Create block
        block = VolunteerBlock(
            volunteer_id=volunteer_id,
            status=BlockStatus.ACTIVE,
            reason=reason,
            description=description,
            blocked_events_initial=blocked_events,
            blocked_events_remaining=blocked_events,
            created_by=created_by
        )
        
        self.db.add(block)
        await self.db.commit()
        await self.db.refresh(block)
        
        # Create BLOCK_APPLIED notification (non-blocking)
        try:
            from app.services.notification_service import NotificationService
            from app.models.notification import NotificationType
            notification_service = NotificationService(self.db)
            await notification_service.create_notification(
                user_id=volunteer_id,
                notification_type=NotificationType.BLOCK_APPLIED,
                title="Participation Restriction Applied",
                message=f"You have been restricted from participating in upcoming events. Reason: {reason}"
            )
        except Exception as e:
            # Log notification creation failure but don't fail the block creation
            import logging
            logging.warning(f"Failed to create BLOCK_APPLIED notification for block {block.id}: {str(e)}")
        
        return block
    
    async def remove_block(
        self,
        block_id: UUID,
        removed_by: UUID,
        removal_reason: str
    ) -> VolunteerBlock:
        """
        Remove an active volunteer block.
        
        Per API Contract:
        - Administrators may remove a block at any time
        - Changes status to REMOVED
        - Records removal action
        
        Args:
            block_id: Block ID to remove
            removed_by: Admin user ID performing removal
            removal_reason: Reason for removal
            
        Returns:
            Updated VolunteerBlock
            
        Raises:
            HTTPException 404: Block not found
            HTTPException 409: Block is not ACTIVE
        """
        block = await self.get_block(block_id)
        
        if not block:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "code": "BLOCK_NOT_FOUND",
                    "message": "Block not found"
                }
            )
        
        if block.status != BlockStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "BLOCK_NOT_ACTIVE",
                    "message": f"Cannot remove block with status {block.status}"
                }
            )
        
        # Update block status
        block.status = BlockStatus.REMOVED
        block.removed_by = removed_by
        block.removal_reason = removal_reason
        block.removed_at = datetime.now(timezone.utc)
        
        await self.db.commit()
        await self.db.refresh(block)
        
        return block
    
    async def decrement_block_count(self, block_id: UUID) -> Optional[VolunteerBlock]:
        """
        Decrement blocked_events_remaining count.
        
        Per API Contract:
        - After each eligible event, remaining count decreases
        - When count reaches zero, status changes to COMPLETED
        
        Args:
            block_id: Block ID
            
        Returns:
            Updated VolunteerBlock if found, None otherwise
        """
        block = await self.get_block(block_id)
        
        if not block:
            return None
        
        if block.status != BlockStatus.ACTIVE:
            return block
        
        block.blocked_events_remaining -= 1
        
        # Complete block when count reaches zero
        if block.blocked_events_remaining <= 0:
            block.status = BlockStatus.COMPLETED
            block.completed_at = datetime.now(timezone.utc)
        
        await self.db.commit()
        await self.db.refresh(block)
        
        return block
    
    async def is_volunteer_blocked(self, volunteer_id: UUID) -> bool:
        """
        Check if volunteer has an active block.
        
        Args:
            volunteer_id: Volunteer to check
            
        Returns:
            True if ACTIVE block exists, False otherwise
        """
        block = await self.get_user_active_block(volunteer_id)
        return block is not None
    
    async def get_unread_count(self, volunteer_id: UUID) -> int:
        """
        Count active blocks for a volunteer (should be 0 or 1).
        
        Args:
            volunteer_id: Volunteer to check
            
        Returns:
            Count of active blocks (0 or 1)
        """
        result = await self.db.execute(
            select(func.count(VolunteerBlock.id)).where(
                and_(
                    VolunteerBlock.volunteer_id == volunteer_id,
                    VolunteerBlock.status == BlockStatus.ACTIVE
                )
            )
        )
        count = result.scalar()
        return count or 0
