"""
Unit tests for synchronization lock manager.

Tests verify concurrent synchronization prevention for the same member/device pair.
"""

import pytest
import asyncio
from uuid import uuid4

from app.services.sync_lock_manager import SyncLockManager, get_sync_lock_manager


@pytest.mark.asyncio
async def test_acquire_sync_lock_first_time():
    """Test that first lock acquisition succeeds."""
    manager = SyncLockManager()
    member_id = uuid4()
    device_id = uuid4()
    
    acquired = await manager.acquire_sync_lock(member_id, device_id)
    
    assert acquired is True
    
    # Cleanup
    await manager.release_sync_lock(member_id, device_id)


@pytest.mark.asyncio
async def test_acquire_sync_lock_while_locked():
    """Test that second acquisition fails while lock is held."""
    manager = SyncLockManager()
    member_id = uuid4()
    device_id = uuid4()
    
    # First acquisition succeeds
    acquired1 = await manager.acquire_sync_lock(member_id, device_id)
    assert acquired1 is True
    
    # Second acquisition fails
    acquired2 = await manager.acquire_sync_lock(member_id, device_id)
    assert acquired2 is False
    
    # Cleanup
    await manager.release_sync_lock(member_id, device_id)


@pytest.mark.asyncio
async def test_acquire_sync_lock_after_release():
    """Test that lock can be acquired after being released."""
    manager = SyncLockManager()
    member_id = uuid4()
    device_id = uuid4()
    
    # First acquisition
    acquired1 = await manager.acquire_sync_lock(member_id, device_id)
    assert acquired1 is True
    
    # Release lock
    await manager.release_sync_lock(member_id, device_id)
    
    # Second acquisition succeeds after release
    acquired2 = await manager.acquire_sync_lock(member_id, device_id)
    assert acquired2 is True
    
    # Cleanup
    await manager.release_sync_lock(member_id, device_id)


@pytest.mark.asyncio
async def test_different_member_device_pairs_dont_block():
    """Test that different member/device pairs can acquire locks independently."""
    manager = SyncLockManager()
    member1_id = uuid4()
    device1_id = uuid4()
    member2_id = uuid4()
    device2_id = uuid4()
    
    # First pair acquires lock
    acquired1 = await manager.acquire_sync_lock(member1_id, device1_id)
    assert acquired1 is True
    
    # Second pair can also acquire lock
    acquired2 = await manager.acquire_sync_lock(member2_id, device2_id)
    assert acquired2 is True
    
    # Cleanup
    await manager.release_sync_lock(member1_id, device1_id)
    await manager.release_sync_lock(member2_id, device2_id)


@pytest.mark.asyncio
async def test_same_member_different_devices_dont_block():
    """Test that same member with different devices can sync concurrently."""
    manager = SyncLockManager()
    member_id = uuid4()
    device1_id = uuid4()
    device2_id = uuid4()
    
    # First device acquires lock
    acquired1 = await manager.acquire_sync_lock(member_id, device1_id)
    assert acquired1 is True
    
    # Second device can also acquire lock
    acquired2 = await manager.acquire_sync_lock(member_id, device2_id)
    assert acquired2 is True
    
    # Cleanup
    await manager.release_sync_lock(member_id, device1_id)
    await manager.release_sync_lock(member_id, device2_id)


@pytest.mark.asyncio
async def test_is_sync_in_progress():
    """Test sync in progress detection."""
    manager = SyncLockManager()
    member_id = uuid4()
    device_id = uuid4()
    
    # No sync in progress initially
    in_progress = await manager.is_sync_in_progress(member_id, device_id)
    assert in_progress is False
    
    # Acquire lock
    await manager.acquire_sync_lock(member_id, device_id)
    
    # Sync is now in progress
    in_progress = await manager.is_sync_in_progress(member_id, device_id)
    assert in_progress is True
    
    # Release lock
    await manager.release_sync_lock(member_id, device_id)
    
    # No sync in progress after release
    in_progress = await manager.is_sync_in_progress(member_id, device_id)
    assert in_progress is False


@pytest.mark.asyncio
async def test_release_without_acquire_is_safe():
    """Test that releasing a lock that wasn't acquired doesn't cause errors."""
    manager = SyncLockManager()
    member_id = uuid4()
    device_id = uuid4()
    
    # Should not raise exception
    await manager.release_sync_lock(member_id, device_id)


@pytest.mark.asyncio
async def test_get_sync_lock_manager_returns_singleton():
    """Test that get_sync_lock_manager returns the same instance."""
    manager1 = get_sync_lock_manager()
    manager2 = get_sync_lock_manager()
    
    assert manager1 is manager2


@pytest.mark.asyncio
async def test_concurrent_acquisitions_only_one_succeeds():
    """Test that concurrent lock acquisitions only allow one to succeed."""
    manager = SyncLockManager()
    member_id = uuid4()
    device_id = uuid4()
    
    results = []
    
    async def try_acquire():
        acquired = await manager.acquire_sync_lock(member_id, device_id)
        results.append(acquired)
        if acquired:
            # Hold lock briefly
            await asyncio.sleep(0.01)
            await manager.release_sync_lock(member_id, device_id)
    
    # Launch multiple concurrent acquisition attempts
    await asyncio.gather(
        try_acquire(),
        try_acquire(),
        try_acquire()
    )
    
    # Only one should have succeeded
    assert results.count(True) == 1
    assert results.count(False) == 2


@pytest.mark.asyncio
async def test_lock_cleanup_after_exception():
    """Test that locks are properly released even if an exception occurs."""
    manager = SyncLockManager()
    member_id = uuid4()
    device_id = uuid4()
    
    # Simulate synchronization with exception
    try:
        acquired = await manager.acquire_sync_lock(member_id, device_id)
        assert acquired is True
        
        # Simulate exception during processing
        raise ValueError("Simulated error")
    except ValueError:
        pass
    finally:
        await manager.release_sync_lock(member_id, device_id)
    
    # Lock should be available after cleanup
    acquired_again = await manager.acquire_sync_lock(member_id, device_id)
    assert acquired_again is True
    
    # Cleanup
    await manager.release_sync_lock(member_id, device_id)
