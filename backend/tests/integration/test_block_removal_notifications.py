"""Integration tests for block removal notification creation."""

import pytest
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.notification import Notification, NotificationType, NotificationStatus
from app.models.volunteer_block import BlockStatus
from app.schemas.volunteer_block import RemoveBlockRequest


@pytest.fixture
async def admin_token(test_admin_user):
    """Create JWT token for admin user."""
    token = create_access_token(data={"sub": str(test_admin_user.id)})
    return token


@pytest.fixture
async def member_token(test_member_user):
    """Create JWT token for member user."""
    token = create_access_token(data={"sub": str(test_member_user.id)})
    return token


@pytest.fixture
async def override_get_db(test_db):
    """Override get_db dependency to use test database."""
    async def _override_get_db():
        yield test_db
    
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_block_removed_notification_created_on_manual_removal(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user,
    admin_token,
    override_get_db
):
    """Test: BLOCK_REMOVED notification is created when admin removes a block."""
    from app.services.block_service import BlockService
    
    service = BlockService(test_db)
    
    # Create a block
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Unauthorized venue exit",
        created_by=test_admin_user.id
    )
    
    # Remove the block via API
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/blocks/{block.id}/remove",
            json={"reason": "Administrative review completed"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
    
    assert response.status_code == 200
    
    # Verify BLOCK_REMOVED notification was created
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.BLOCK_REMOVED
        )
    )
    notifications = result.scalars().all()
    
    assert len(notifications) == 1, "Exactly one BLOCK_REMOVED notification should be created"
    
    notification = notifications[0]
    assert notification.user_id == test_member_user.id
    assert notification.type == NotificationType.BLOCK_REMOVED
    assert notification.status == NotificationStatus.UNREAD
    assert "Participation Restriction Removed" in notification.title
    assert "removed" in notification.message.lower()


@pytest.mark.asyncio
async def test_block_removed_notification_contains_removal_reason(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user,
    admin_token,
    override_get_db
):
    """Test: BLOCK_REMOVED notification includes the removal reason."""
    from app.services.block_service import BlockService
    
    service = BlockService(test_db)
    
    # Create a block
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    removal_reason = "Appeal granted after evidence review"
    
    # Remove the block via API
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/blocks/{block.id}/remove",
            json={"reason": removal_reason},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
    
    assert response.status_code == 200
    
    # Verify notification contains the removal reason
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.BLOCK_REMOVED
        )
    )
    notification = result.scalar_one_or_none()
    
    assert notification is not None
    assert removal_reason in notification.message


@pytest.mark.asyncio
async def test_block_removal_succeeds_even_if_notification_fails(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user,
    admin_token,
    override_get_db,
    monkeypatch
):
    """Test: Block removal succeeds even if BLOCK_REMOVED notification fails."""
    from app.services.block_service import BlockService
    
    service = BlockService(test_db)
    
    # Create a block
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    # Mock the notification service to raise an exception
    async def mock_create_notification(*args, **kwargs):
        raise Exception("Simulated notification service failure")
    
    from app.services import notification_service
    monkeypatch.setattr(
        notification_service.NotificationService,
        "create_notification",
        mock_create_notification
    )
    
    # Remove the block via API - should still succeed
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/blocks/{block.id}/remove",
            json={"reason": "Test removal"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
    
    assert response.status_code == 200
    
    # Verify block was actually removed
    result = await test_db.execute(
        select(VolunteerBlock).where(VolunteerBlock.id == block.id)
    )
    persisted_block = result.scalar_one_or_none()
    assert persisted_block is not None
    assert persisted_block.status == BlockStatus.REMOVED


@pytest.mark.asyncio
async def test_block_removed_notification_unread(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user,
    admin_token,
    override_get_db
):
    """Test: BLOCK_REMOVED notification is created as UNREAD."""
    from app.services.block_service import BlockService
    
    service = BlockService(test_db)
    
    # Create a block
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    # Remove the block via API
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/blocks/{block.id}/remove",
            json={"reason": "Test removal"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
    
    assert response.status_code == 200
    
    # Verify notification is unread
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.BLOCK_REMOVED
        )
    )
    notification = result.scalar_one_or_none()
    
    assert notification is not None
    assert notification.status == NotificationStatus.UNREAD
    assert notification.read_at is None


@pytest.mark.asyncio
async def test_no_duplicate_block_removed_notifications(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user,
    admin_token,
    override_get_db
):
    """Test: Only one BLOCK_REMOVED notification is created per removal."""
    from app.services.block_service import BlockService
    
    service = BlockService(test_db)
    
    # Create a block
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    # Remove the block via API
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/blocks/{block.id}/remove",
            json={"reason": "Test removal"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
    
    assert response.status_code == 200
    
    # Verify exactly one BLOCK_REMOVED notification exists
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.BLOCK_REMOVED
        )
    )
    notifications = result.scalars().all()
    
    assert len(notifications) == 1, "Should have exactly one BLOCK_REMOVED notification"


from app.models.volunteer_block import VolunteerBlock
