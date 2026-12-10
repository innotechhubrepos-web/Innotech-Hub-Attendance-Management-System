"""Notification service for managing notification persistence and read state."""

from uuid import UUID
from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from fastapi import HTTPException, status

from app.models.notification import Notification, NotificationStatus, NotificationType


class NotificationService:
    """Service for notification operations with read-state persistence."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_notifications(
        self,
        user_id: UUID,
        status_filter: Optional[NotificationStatus] = None,
        type_filter: Optional[NotificationType] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Notification]:
        """
        Get notifications for a user with optional filters.
        
        Args:
            user_id: Authenticated user ID
            status_filter: Optional status filter (UNREAD or READ)
            type_filter: Optional notification type filter
            limit: Maximum results to return
            offset: Pagination offset
            
        Returns:
            List of Notification objects ordered by most recent first
        """
        query = select(Notification).where(
            Notification.user_id == user_id
        )
        
        # Apply status filter
        if status_filter is not None:
            if status_filter == NotificationStatus.UNREAD:
                query = query.where(Notification.read_at.is_(None))
            elif status_filter == NotificationStatus.READ:
                query = query.where(Notification.read_at.isnot(None))
        
        # Apply type filter
        if type_filter is not None:
            query = query.where(Notification.type == type_filter)
        
        # Order by most recent first, apply pagination
        query = query.order_by(Notification.created_at.desc()).offset(offset).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_notification(
        self,
        notification_id: UUID,
        user_id: UUID
    ) -> Optional[Notification]:
        """
        Get a single notification with authorization check.
        
        Args:
            notification_id: Notification ID
            user_id: Authenticated user ID (for authorization)
            
        Returns:
            Notification if found and belongs to user, None otherwise
        """
        result = await self.db.execute(
            select(Notification).where(
                and_(
                    Notification.id == notification_id,
                    Notification.user_id == user_id
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def get_unread_count(self, user_id: UUID) -> int:
        """
        Get count of unread notifications for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Count of notifications where read_at IS NULL
        """
        result = await self.db.execute(
            select(func.count(Notification.id)).where(
                and_(
                    Notification.user_id == user_id,
                    Notification.read_at.is_(None)
                )
            )
        )
        count = result.scalar()
        return count or 0
    
    async def mark_as_read(
        self,
        notification_id: UUID,
        user_id: UUID
    ) -> Notification:
        """
        Mark a notification as read.
        
        Args:
            notification_id: Notification ID
            user_id: Authenticated user ID (for authorization)
            
        Returns:
            Updated Notification
            
        Raises:
            HTTPException 404: Notification not found or not owned by user
        """
        notification = await self.get_notification(notification_id, user_id)
        
        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Notification not found"}
            )
        
        # Update status and read_at timestamp
        notification.status = NotificationStatus.READ
        notification.read_at = datetime.now(timezone.utc)
        
        await self.db.commit()
        await self.db.refresh(notification)
        
        return notification
    
    async def mark_all_as_read(self, user_id: UUID) -> int:
        """
        Mark all unread notifications as read for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Count of notifications updated
        """
        now = datetime.now(timezone.utc)
        
        # Update all unread notifications for this user
        result = await self.db.execute(
            select(Notification).where(
                and_(
                    Notification.user_id == user_id,
                    Notification.read_at.is_(None)
                )
            )
        )
        notifications = result.scalars().all()
        
        for notification in notifications:
            notification.status = NotificationStatus.READ
            notification.read_at = now
        
        await self.db.commit()
        
        return len(notifications)
    
    async def create_notification(
        self,
        user_id: UUID,
        notification_type: NotificationType,
        title: str,
        message: str,
        attendance_id: Optional[UUID] = None
    ) -> Notification:
        """
        Create a new notification.
        
        Args:
            user_id: Recipient user ID
            notification_type: Type of notification
            title: Notification title
            message: Notification message
            attendance_id: Optional related attendance record ID
            
        Returns:
            Created Notification object
        """
        notification = Notification(
            user_id=user_id,
            attendance_id=attendance_id,
            type=notification_type,
            title=title,
            message=message,
            status=NotificationStatus.UNREAD,
            read_at=None
        )
        
        self.db.add(notification)
        await self.db.commit()
        await self.db.refresh(notification)
        
        return notification
