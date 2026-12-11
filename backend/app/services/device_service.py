"""Device registration and validation service for synchronization security."""
from datetime import datetime, timezone
from uuid import UUID
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.models.member_device import MemberDevice
from app.services.security_event_service import create_security_event


async def register_or_update_device(
    db: AsyncSession,
    member_id: UUID,
    device_id: UUID
) -> MemberDevice:
    """
    Register a new device or update last_seen for an existing device.
    
    Implements implicit device registration: devices are automatically registered
    on first valid synchronization attempt.
    
    Args:
        db: Database session
        member_id: Member who owns the device
        device_id: Device identifier
        
    Returns:
        MemberDevice record (newly created or updated)
        
    Raises:
        HTTPException: If device is registered to another member
    """
    # Check if device exists
    result = await db.execute(
        select(MemberDevice).where(
            MemberDevice.device_id == device_id
        )
    )
    existing_device = result.scalar_one_or_none()
    
    if existing_device:
        # Device exists - verify ownership
        if existing_device.member_id != member_id:
            # Device belongs to another member - record security event and reject
            await create_security_event(
                db=db,
                user_id=member_id,
                detection_type="CROSS_MEMBER_DEVICE_USAGE",
                description=f"Member {member_id} attempted to use device {device_id} registered to member {existing_device.member_id}",
                device_information={
                    "device_id": str(device_id),
                    "registered_member_id": str(existing_device.member_id),
                    "attempting_member_id": str(member_id)
                }
            )
            
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "DEVICE_REGISTERED_TO_ANOTHER_MEMBER",
                    "message": "This device is registered to another member."
                }
            )
        
        # Device belongs to this member - update last_seen
        existing_device.last_seen = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(existing_device)
        return existing_device
    
    # Device doesn't exist - register it (implicit registration)
    new_device = MemberDevice(
        member_id=member_id,
        device_id=device_id,
        is_active=True
    )
    
    db.add(new_device)
    
    try:
        await db.commit()
        await db.refresh(new_device)
        return new_device
    except IntegrityError:
        # Race condition: device was registered by another request
        await db.rollback()
        
        # Re-fetch and validate ownership
        result = await db.execute(
            select(MemberDevice).where(
                MemberDevice.device_id == device_id
            )
        )
        race_device = result.scalar_one_or_none()
        
        if race_device and race_device.member_id != member_id:
            # Device was registered to another member in race condition
            await create_security_event(
                db=db,
                user_id=member_id,
                detection_type="CROSS_MEMBER_DEVICE_USAGE",
                description=f"Member {member_id} attempted to use device {device_id} registered to member {race_device.member_id}",
                device_information={
                    "device_id": str(device_id),
                    "registered_member_id": str(race_device.member_id),
                    "attempting_member_id": str(member_id)
                }
            )
            
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "DEVICE_REGISTERED_TO_ANOTHER_MEMBER",
                    "message": "This device is registered to another member."
                }
            )
        
        # Device was registered to the same member - update last_seen
        if race_device:
            race_device.last_seen = datetime.now(timezone.utc)
            await db.commit()
            await db.refresh(race_device)
            return race_device
        
        # Unexpected state - re-raise
        raise


async def validate_device_access(
    db: AsyncSession,
    member_id: UUID,
    device_id: UUID
) -> None:
    """
    Validate that a device is registered, active, and belongs to the member.
    
    This function performs device validation for synchronization security.
    If the device is valid and active, it updates the last_seen timestamp.
    
    Args:
        db: Database session
        member_id: Authenticated member
        device_id: Device attempting synchronization
        
    Raises:
        HTTPException: If device is invalid, inactive, or belongs to another member
    """
    # Get or register device (implicit registration)
    device = await register_or_update_device(db, member_id, device_id)
    
    # Check if device is active
    if not device.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "DEVICE_INACTIVE",
                "message": "This device has been deactivated and cannot synchronize."
            }
        )
    
    # Device is valid and active - last_seen was already updated by register_or_update_device
