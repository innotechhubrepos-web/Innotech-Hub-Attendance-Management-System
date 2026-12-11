"""
Synchronization lock manager for concurrent synchronization prevention.

Prevents the same member/device from running overlapping synchronization requests.
Uses asyncio locks for in-process concurrency control appropriate for the current
backend architecture.
"""

import asyncio
from typing import Dict, Tuple
from uuid import UUID


class SyncLockManager:
    """
    Manages synchronization locks to prevent concurrent synchronization for the same member/device.
    
    Thread-safe lock management using asyncio locks for async request handling.
    Locks are keyed by (member_id, device_id) tuple to allow different member/device
    pairs to synchronize concurrently without blocking each other.
    """
    
    def __init__(self):
        """Initialize the lock manager with empty lock registry."""
        self._locks: Dict[Tuple[UUID, UUID], asyncio.Lock] = {}
        self._lock_registry_lock = asyncio.Lock()  # Protects the locks dictionary itself
    
    async def acquire_sync_lock(self, member_id: UUID, device_id: UUID) -> bool:
        """
        Attempt to acquire synchronization lock for a member/device pair.
        
        Args:
            member_id: Member performing synchronization
            device_id: Device performing synchronization
            
        Returns:
            True if lock was acquired, False if another sync is already in progress
        """
        key = (member_id, device_id)
        
        # Get or create the lock for this member/device pair
        async with self._lock_registry_lock:
            if key not in self._locks:
                self._locks[key] = asyncio.Lock()
            lock = self._locks[key]
        
        # Try to acquire the lock without blocking
        # If lock is already held, return False immediately
        acquired = lock.locked() is False
        
        if acquired:
            await lock.acquire()
        
        return acquired
    
    async def release_sync_lock(self, member_id: UUID, device_id: UUID) -> None:
        """
        Release synchronization lock for a member/device pair.
        
        Args:
            member_id: Member whose synchronization is completing
            device_id: Device whose synchronization is completing
        """
        key = (member_id, device_id)
        
        async with self._lock_registry_lock:
            if key in self._locks:
                lock = self._locks[key]
                if lock.locked():
                    lock.release()
    
    async def is_sync_in_progress(self, member_id: UUID, device_id: UUID) -> bool:
        """
        Check if synchronization is currently in progress for a member/device pair.
        
        Args:
            member_id: Member to check
            device_id: Device to check
            
        Returns:
            True if synchronization is in progress, False otherwise
        """
        key = (member_id, device_id)
        
        async with self._lock_registry_lock:
            if key in self._locks:
                return self._locks[key].locked()
            return False


# Global singleton instance
_sync_lock_manager = SyncLockManager()


def get_sync_lock_manager() -> SyncLockManager:
    """
    Get the global synchronization lock manager instance.
    
    Returns:
        Singleton SyncLockManager instance
    """
    return _sync_lock_manager
