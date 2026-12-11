"""
Integration tests for device registration and validation in synchronization.

Tests verify implicit device registration, cross-member device protection,
inactive device handling, and integration with synchronization flow.
"""

import pytest
from httpx import AsyncClient, ASGITransport
from uuid import uuid4
from datetime import datetime, timezone
from sqlalchemy import select

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.member_device import MemberDevice
from app.models.spoofing_event import SpoofingEvent


@pytest.fixture
async def member1_token(test_member_user):
    """Create JWT token for first member user."""
    token = create_access_token(data={"sub": str(test_member_user.id)})
    return token


@pytest.fixture
async def member2_token(test_db):
    """Create JWT token for second member user."""
    from app.models.user import User, UserRole
    from app.core.security import hash_password
    
    # Create second member
    member2 = User(
        email="member2@test.com",
        full_name="Member Two",
        password_hash=hash_password("password123"),
        role=UserRole.MEMBER
    )
    test_db.add(member2)
    await test_db.commit()
    await test_db.refresh(member2)
    
    token = create_access_token(data={"sub": str(member2.id)})
    return token, member2.id


@pytest.fixture
async def override_get_db(test_db):
    """Override get_db dependency to use test database."""
    async def _override_get_db():
        try:
            yield test_db
        finally:
            # Session cleanup is handled by the test_db fixture
            pass
    
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_first_sync_registers_device(member1_token, override_get_db, test_db, test_member_user):
    """Test that first synchronization automatically registers the device."""
    device_id = uuid4()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member1_token}"},
            json={
                "deviceId": str(device_id),
                "operations": [
                    {
                        "operationId": str(uuid4()),
                        "operationType": "UNKNOWN_TYPE",  # Use unknown type to avoid business logic
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 1
    
    # Verify device was registered
    result = await test_db.execute(
        select(MemberDevice).where(MemberDevice.device_id == device_id)
    )
    device = result.scalar_one_or_none()
    
    assert device is not None
    assert device.member_id == test_member_user.id
    assert device.device_id == device_id
    assert device.is_active is True


@pytest.mark.asyncio
async def test_subsequent_sync_updates_last_seen(member1_token, override_get_db, test_db, test_member_user):
    """Test that subsequent synchronization updates last_seen timestamp."""
    device_id = uuid4()
    
    # First sync
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response1 = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member1_token}"},
            json={
                "deviceId": str(device_id),
                "operations": [
                    {
                        "operationId": str(uuid4()),
                        "operationType": "UNKNOWN_TYPE",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        assert response1.status_code == 200
    
    # Get first last_seen
    result = await test_db.execute(
        select(MemberDevice).where(MemberDevice.device_id == device_id)
    )
    device1 = result.scalar_one()
    first_last_seen = device1.last_seen
    
    # Second sync
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response2 = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member1_token}"},
            json={
                "deviceId": str(device_id),
                "operations": [
                    {
                        "operationId": str(uuid4()),
                        "operationType": "UNKNOWN_TYPE",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        assert response2.status_code == 200
    
    # Verify last_seen was updated
    result = await test_db.execute(
        select(MemberDevice).where(MemberDevice.device_id == device_id)
    )
    device2 = result.scalar_one()
    
    assert device2.last_seen >= first_last_seen


@pytest.mark.asyncio
async def test_cross_member_device_usage_rejected(member1_token, member2_token, override_get_db, test_db):
    """Test that device registered to one member cannot be used by another member."""
    device_id = uuid4()
    member2_tok, member2_id = member2_token
    
    # Member 1 registers device
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response1 = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member1_token}"},
            json={
                "deviceId": str(device_id),
                "operations": [
                    {
                        "operationId": str(uuid4()),
                        "operationType": "UNKNOWN_TYPE",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        assert response1.status_code == 200
    
    # Member 2 attempts to use same device
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response2 = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member2_tok}"},
            json={
                "deviceId": str(device_id),
                "operations": [
                    {
                        "operationId": str(uuid4()),
                        "operationType": "UNKNOWN_TYPE",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        
        # Synchronization should be rejected
        assert response2.status_code == 403
        data = response2.json()
        assert data["detail"]["code"] == "DEVICE_REGISTERED_TO_ANOTHER_MEMBER"
    
    # Verify security event was created
    result = await test_db.execute(
        select(SpoofingEvent).where(
            SpoofingEvent.user_id == member2_id,
            SpoofingEvent.detection_type == "CROSS_MEMBER_DEVICE_USAGE"
        )
    )
    security_event = result.scalar_one_or_none()
    
    assert security_event is not None
    assert security_event.detection_type == "CROSS_MEMBER_DEVICE_USAGE"


@pytest.mark.asyncio
async def test_inactive_device_rejected(member1_token, override_get_db, test_db, test_member_user):
    """Test that inactive devices cannot synchronize."""
    device_id = uuid4()
    
    # First sync to register device
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response1 = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member1_token}"},
            json={
                "deviceId": str(device_id),
                "operations": [
                    {
                        "operationId": str(uuid4()),
                        "operationType": "UNKNOWN_TYPE",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        assert response1.status_code == 200
    
    # Deactivate device
    result = await test_db.execute(
        select(MemberDevice).where(MemberDevice.device_id == device_id)
    )
    device = result.scalar_one()
    device.is_active = False
    await test_db.commit()
    
    # Attempt to sync with inactive device
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response2 = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member1_token}"},
            json={
                "deviceId": str(device_id),
                "operations": [
                    {
                        "operationId": str(uuid4()),
                        "operationType": "UNKNOWN_TYPE",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        
        # Synchronization should be rejected
        assert response2.status_code == 403
        data = response2.json()
        assert data["detail"]["code"] == "DEVICE_INACTIVE"


@pytest.mark.asyncio
async def test_cross_member_device_does_not_process_operations(member1_token, member2_token, override_get_db, test_db):
    """Test that operations are not processed when device belongs to another member."""
    device_id = uuid4()
    member2_tok, member2_id = member2_token
    operation_id = uuid4()
    
    # Member 1 registers device
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response1 = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member1_token}"},
            json={
                "deviceId": str(device_id),
                "operations": [
                    {
                        "operationId": str(uuid4()),
                        "operationType": "UNKNOWN_TYPE",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        assert response1.status_code == 200
    
    # Member 2 attempts to use same device with operation
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response2 = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member2_tok}"},
            json={
                "deviceId": str(device_id),
                "operations": [
                    {
                        "operationId": str(operation_id),
                        "operationType": "UNKNOWN_TYPE",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        
        # Synchronization should be rejected before processing operations
        assert response2.status_code == 403
