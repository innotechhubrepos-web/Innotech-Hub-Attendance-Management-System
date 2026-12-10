"""Unit tests for block service."""

import pytest
from uuid import uuid4
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException

from app.models.volunteer_block import VolunteerBlock, BlockStatus
from app.services.block_service import BlockService


@pytest.mark.asyncio
async def test_create_block_success(test_db, test_member_user, test_admin_user):
    """Test: Create block successfully for a volunteer."""
    service = BlockService(test_db)
    
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Unauthorized venue exit",
        description="Left event boundary without approval",
        blocked_events=3,
        created_by=test_admin_user.id
    )
    
    assert block.id is not None
    assert block.volunteer_id == test_member_user.id
    assert block.status == BlockStatus.ACTIVE
    assert block.reason == "Unauthorized venue exit"
    assert block.blocked_events_remaining == 3
    assert block.created_by == test_admin_user.id


@pytest.mark.asyncio
async def test_create_block_duplicate_active_block(test_db, test_member_user, test_admin_user):
    """Test: 409 when volunteer already has ACTIVE block."""
    service = BlockService(test_db)
    
    # Create first block
    await service.create_block(
        volunteer_id=test_member_user.id,
        reason="First violation",
        created_by=test_admin_user.id
    )
    
    # Try to create second block
    with pytest.raises(HTTPException) as exc_info:
        await service.create_block(
            volunteer_id=test_member_user.id,
            reason="Second violation",
            created_by=test_admin_user.id
        )
    
    assert exc_info.value.status_code == 409
    assert exc_info.value.detail["code"] == "ACTIVE_BLOCK_EXISTS"


@pytest.mark.asyncio
async def test_get_user_active_block(test_db, test_member_user, test_admin_user):
    """Test: Get active block for user."""
    service = BlockService(test_db)
    
    # No block initially
    block = await service.get_user_active_block(test_member_user.id)
    assert block is None
    
    # Create block
    created = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    # Now retrieve it
    block = await service.get_user_active_block(test_member_user.id)
    assert block is not None
    assert block.id == created.id
    assert block.status == BlockStatus.ACTIVE


@pytest.mark.asyncio
async def test_get_block(test_db, test_member_user, test_admin_user):
    """Test: Get block by ID."""
    service = BlockService(test_db)
    
    created = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    block = await service.get_block(created.id)
    assert block is not None
    assert block.id == created.id
    assert block.reason == "Test violation"


@pytest.mark.asyncio
async def test_get_block_not_found(test_db):
    """Test: Get non-existent block returns None."""
    service = BlockService(test_db)
    block = await service.get_block(uuid4())
    assert block is None


@pytest.mark.asyncio
async def test_remove_block_success(test_db, test_member_user, test_admin_user):
    """Test: Remove active block successfully."""
    service = BlockService(test_db)
    
    created = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    # Remove block
    removed = await service.remove_block(
        block_id=created.id,
        removed_by=test_admin_user.id,
        removal_reason="Administrative review completed"
    )
    
    assert removed.status == BlockStatus.REMOVED
    assert removed.removed_by == test_admin_user.id
    assert removed.removal_reason == "Administrative review completed"
    assert removed.removed_at is not None


@pytest.mark.asyncio
async def test_remove_block_not_found(test_db, test_admin_user):
    """Test: 404 when removing non-existent block."""
    service = BlockService(test_db)
    
    with pytest.raises(HTTPException) as exc_info:
        await service.remove_block(
            block_id=uuid4(),
            removed_by=test_admin_user.id,
            removal_reason="Test"
        )
    
    assert exc_info.value.status_code == 404
    assert exc_info.value.detail["code"] == "BLOCK_NOT_FOUND"


@pytest.mark.asyncio
async def test_remove_block_not_active(test_db, test_member_user, test_admin_user):
    """Test: 409 when removing non-ACTIVE block."""
    service = BlockService(test_db)
    
    created = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    # Remove it
    await service.remove_block(
        block_id=created.id,
        removed_by=test_admin_user.id,
        removal_reason="First removal"
    )
    
    # Try to remove again
    with pytest.raises(HTTPException) as exc_info:
        await service.remove_block(
            block_id=created.id,
            removed_by=test_admin_user.id,
            removal_reason="Second removal"
        )
    
    assert exc_info.value.status_code == 409
    assert exc_info.value.detail["code"] == "BLOCK_NOT_ACTIVE"


@pytest.mark.asyncio
async def test_decrement_block_count(test_db, test_member_user, test_admin_user):
    """Test: Decrement block count."""
    service = BlockService(test_db)
    
    created = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        blocked_events=3,
        created_by=test_admin_user.id
    )
    
    # Decrement once
    block = await service.decrement_block_count(created.id)
    assert block.blocked_events_remaining == 2
    assert block.status == BlockStatus.ACTIVE
    
    # Decrement twice more
    await service.decrement_block_count(created.id)
    block = await service.decrement_block_count(created.id)
    
    # Should now be COMPLETED
    assert block.blocked_events_remaining == 0
    assert block.status == BlockStatus.COMPLETED
    assert block.completed_at is not None


@pytest.mark.asyncio
async def test_list_blocks(test_db, test_member_user, test_admin_user):
    """Test: List blocks with filters."""
    service = BlockService(test_db)
    
    # Create multiple blocks
    block1 = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Violation 1",
        created_by=test_admin_user.id
    )
    
    # Can't create another active block for same user, so create for different user
    from app.models.user import User
    user2 = User(
        id=uuid4(),
        full_name="Test User 2",
        email="test2@test.com",
        password_hash="hash",
        role="member"
    )
    test_db.add(user2)
    await test_db.commit()
    
    block2 = await service.create_block(
        volunteer_id=user2.id,
        reason="Violation 2",
        created_by=test_admin_user.id
    )
    
    # Remove one block
    await service.remove_block(
        block_id=block2.id,
        removed_by=test_admin_user.id,
        removal_reason="Removed"
    )
    
    # List all ACTIVE blocks
    active_blocks = await service.list_blocks(status_filter=BlockStatus.ACTIVE)
    assert len(active_blocks) == 1
    assert active_blocks[0].id == block1.id
    
    # List all REMOVED blocks
    removed_blocks = await service.list_blocks(status_filter=BlockStatus.REMOVED)
    assert len(removed_blocks) == 1
    assert removed_blocks[0].id == block2.id


@pytest.mark.asyncio
async def test_is_volunteer_blocked(test_db, test_member_user, test_admin_user):
    """Test: Check if volunteer is blocked."""
    service = BlockService(test_db)
    
    # Not blocked initially
    is_blocked = await service.is_volunteer_blocked(test_member_user.id)
    assert is_blocked is False
    
    # Create block
    await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    # Now blocked
    is_blocked = await service.is_volunteer_blocked(test_member_user.id)
    assert is_blocked is True
