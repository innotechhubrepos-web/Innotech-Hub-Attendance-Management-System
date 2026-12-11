"""Unit tests for block notification creation and integration."""

import pytest
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.volunteer_block import VolunteerBlock, BlockStatus
from app.models.notification import Notification, NotificationType, NotificationStatus
from app.services.block_service import BlockService


@pytest.mark.asyncio
async def test_block_applied_notification_created_on_block_creation(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user
):
    """Test: BLOCK_APPLIED notification is created when volunteer is blocked."""
    service = BlockService(test_db)
    
    # Create a block
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Unauthorized venue exit",
        description="Left boundary without permission",
        blocked_events=3,
        created_by=test_admin_user.id
    )
    
    # Verify block was created
    assert block.id is not None
    assert block.status == BlockStatus.ACTIVE
    
    # Verify BLOCK_APPLIED notification was created for the volunteer
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.BLOCK_APPLIED
        )
    )
    notifications = result.scalars().all()
    
    assert len(notifications) == 1, "Exactly one BLOCK_APPLIED notification should be created"
    
    notification = notifications[0]
    assert notification.user_id == test_member_user.id
    assert notification.type == NotificationType.BLOCK_APPLIED
    assert notification.status == NotificationStatus.UNREAD
    assert "Participation Restriction Applied" in notification.title
    assert "restricted from participating" in notification.message
    assert "Unauthorized venue exit" in notification.message


@pytest.mark.asyncio
async def test_block_applied_notification_contains_reason(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user
):
    """Test: BLOCK_APPLIED notification includes the block reason."""
    service = BlockService(test_db)
    
    custom_reason = "Excessive absences during session"
    
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason=custom_reason,
        created_by=test_admin_user.id
    )
    
    # Verify notification contains the reason
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.BLOCK_APPLIED
        )
    )
    notification = result.scalar_one_or_none()
    
    assert notification is not None
    assert custom_reason in notification.message


@pytest.mark.asyncio
async def test_block_creation_succeeds_even_if_notification_fails(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user,
    monkeypatch
):
    """Test: Block creation succeeds even if notification creation fails (non-blocking)."""
    service = BlockService(test_db)
    
    # Mock the notification service to raise an exception
    async def mock_create_notification(*args, **kwargs):
        raise Exception("Simulated notification service failure")
    
    from app.services import notification_service
    monkeypatch.setattr(
        notification_service.NotificationService,
        "create_notification",
        mock_create_notification
    )
    
    # Block creation should still succeed
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    assert block is not None
    assert block.status == BlockStatus.ACTIVE
    
    # Verify block was saved to database
    result = await test_db.execute(
        select(VolunteerBlock).where(VolunteerBlock.id == block.id)
    )
    persisted_block = result.scalar_one_or_none()
    assert persisted_block is not None


@pytest.mark.asyncio
async def test_no_duplicate_block_applied_notifications(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user
):
    """Test: Only one BLOCK_APPLIED notification is created per block (no duplicates)."""
    service = BlockService(test_db)
    
    # Create a block
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    # Verify exactly one BLOCK_APPLIED notification exists
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.BLOCK_APPLIED
        )
    )
    notifications = result.scalars().all()
    
    assert len(notifications) == 1, "Should have exactly one BLOCK_APPLIED notification"


@pytest.mark.asyncio
async def test_block_applied_notification_unread(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user
):
    """Test: BLOCK_APPLIED notification is created as UNREAD."""
    service = BlockService(test_db)
    
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    # Verify notification is unread
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.BLOCK_APPLIED
        )
    )
    notification = result.scalar_one_or_none()
    
    assert notification is not None
    assert notification.status == NotificationStatus.UNREAD
    assert notification.read_at is None
