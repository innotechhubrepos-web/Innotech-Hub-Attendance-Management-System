"""Integration tests for block auto-completion with event counter decrement."""

import pytest
from uuid import uuid4
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.block_service import BlockService
from app.models.volunteer_block import BlockStatus


@pytest.mark.asyncio
async def test_block_counter_decrements_from_3_to_2_on_service_call(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user
):
    """
    Test: Block counter decrements from 3 to 2 when decrement_block_count is called.
    
    This is a service-level test for the decrement logic.
    Per API_contract.md: "After each eligible event, the remaining block count decreases automatically."
    
    Scenario:
    1. Create block with blocked_events_remaining = 3
    2. Call decrement_block_count()
    3. Verify blocked_events_remaining == 2
    4. Verify status still ACTIVE
    """
    block_service = BlockService(test_db)
    
    # Create block
    block = await block_service.create_block(
        volunteer_id=test_member_user.id,
        reason="Unauthorized venue exit",
        blocked_events=3,
        created_by=test_admin_user.id
    )
    
    # Verify initial state
    assert block.blocked_events_remaining == 3
    assert block.status == BlockStatus.ACTIVE
    
    # Decrement counter
    updated_block = await block_service.decrement_block_count(block.id)
    
    # Verify state after decrement
    assert updated_block.blocked_events_remaining == 2
    assert updated_block.status == BlockStatus.ACTIVE
    assert updated_block.completed_at is None


@pytest.mark.asyncio
async def test_block_auto_completes_when_counter_reaches_zero(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user
):
    """
    Test: Block auto-completes (status -> COMPLETED) when remaining_count reaches 0.
    
    Per API_contract.md Business Rules:
    - When remaining count reaches zero, block status changes to COMPLETED
    
    Scenario:
    1. Create block with blocked_events_remaining = 1
    2. Call decrement_block_count() once
    3. Verify blocked_events_remaining == 0
    4. Verify status == COMPLETED
    5. Verify completed_at is set
    """
    block_service = BlockService(test_db)
    
    # Create block with only 1 event remaining
    block = await block_service.create_block(
        volunteer_id=test_member_user.id,
        reason="Unauthorized venue exit",
        blocked_events=1,
        created_by=test_admin_user.id
    )
    
    # Verify initial state
    assert block.blocked_events_remaining == 1
    assert block.status == BlockStatus.ACTIVE
    assert block.completed_at is None
    
    # Decrement counter (will reach 0)
    updated_block = await block_service.decrement_block_count(block.id)
    
    # Verify auto-completion
    assert updated_block.blocked_events_remaining == 0
    assert updated_block.status == BlockStatus.COMPLETED
    assert updated_block.completed_at is not None
    
    # Verify volunteer is no longer blocked
    is_blocked = await block_service.is_volunteer_blocked(test_member_user.id)
    assert is_blocked is False


@pytest.mark.asyncio
async def test_block_counter_never_goes_negative(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user
):
    """
    Test: Block counter never goes negative.
    
    Per constraints: "Event counter must never go negative"
    
    Scenario:
    1. Create block with blocked_events_remaining = 1
    2. Decrement twice (should stay at 0, not become -1)
    3. Verify blocked_events_remaining == 0 (not -1)
    4. Verify status == COMPLETED
    """
    block_service = BlockService(test_db)
    
    # Create block with 1 event
    block = await block_service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        blocked_events=1,
        created_by=test_admin_user.id
    )
    
    # First decrement (1 -> 0, status becomes COMPLETED)
    await block_service.decrement_block_count(block.id)
    
    # Second decrement (should not go negative)
    updated_block = await block_service.decrement_block_count(block.id)
    
    # Verify state: should stay at 0, not -1
    assert updated_block.blocked_events_remaining == 0
    assert updated_block.status == BlockStatus.COMPLETED
