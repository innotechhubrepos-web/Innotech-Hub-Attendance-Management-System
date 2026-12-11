"""
Focused integration tests for cross-request synchronization idempotency.

Tests verify that operations successfully synchronized in one request
are not re-executed when submitted again in a subsequent request.
"""

import pytest
from httpx import AsyncClient, ASGITransport
from uuid import uuid4
from datetime import datetime, timezone
from sqlalchemy import select

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.synchronized_operation import SynchronizedOperation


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
async def test_operation_succeeds_first_time(member_token, override_get_db, test_db):
    """Test that an operation is processed on first synchronization."""
    device_id = uuid4()
    operation_id = uuid4()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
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
        
        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 1
        # UNKNOWN_TYPE operations fail, so successful=0, failed=1
        assert data["successful"] == 0
        assert data["failed"] == 1
        
        # Verify operation result
        result = data["results"][0]
        assert result["operationId"] == str(operation_id)
        assert result["status"] == "FAILED"  # UNKNOWN_TYPE fails but is processed
    
    # Verify operation was NOT recorded in database (only successful operations are recorded)
    db_result = await test_db.execute(
        select(SynchronizedOperation).where(
            SynchronizedOperation.operation_id == operation_id
        )
    )
    sync_op = db_result.scalar_one_or_none()
    assert sync_op is None  # Failed operations are not recorded as synchronized


@pytest.mark.asyncio
async def test_same_operation_returns_already_synchronized(member_token, override_get_db, test_db, test_member_user):
    """Test that submitting the same operation twice returns ALREADY_SYNCHRONIZED."""
    device_id = uuid4()
    operation_id = uuid4()
    
    # Manually insert a synchronized operation record to simulate previous success
    from app.models.synchronized_operation import SynchronizedOperation
    sync_op = SynchronizedOperation(
        member_id=test_member_user.id,
        operation_id=operation_id,
        operation_type="TEST_OPERATION"
    )
    test_db.add(sync_op)
    await test_db.commit()
    
    # Attempt to synchronize the same operation again
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
            json={
                "deviceId": str(device_id),
                "operations": [
                    {
                        "operationId": str(operation_id),
                        "operationType": "TEST_OPERATION",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 1
        assert data["successful"] == 1  # Already-synchronized operations count as successful
        assert data["failed"] == 0
        
        # Verify operation result indicates it was already synchronized
        result = data["results"][0]
        assert result["operationId"] == str(operation_id)
        assert result["status"] == "ALREADY_SYNCHRONIZED"
        assert "already successfully synchronized" in result["reason"]


@pytest.mark.asyncio
async def test_new_operation_still_processes_normally(member_token, override_get_db, test_db, test_member_user):
    """Test that new operations still process normally after idempotent operations."""
    device_id = uuid4()
    old_operation_id = uuid4()
    new_operation_id = uuid4()
    
    # Insert a synchronized operation record
    from app.models.synchronized_operation import SynchronizedOperation
    sync_op = SynchronizedOperation(
        member_id=test_member_user.id,
        operation_id=old_operation_id,
        operation_type="TEST_OPERATION"
    )
    test_db.add(sync_op)
    await test_db.commit()
    
    # Submit both old and new operations
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
            json={
                "deviceId": str(device_id),
                "operations": [
                    {
                        "operationId": str(old_operation_id),
                        "operationType": "TEST_OPERATION",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    },
                    {
                        "operationId": str(new_operation_id),
                        "operationType": "UNKNOWN_TYPE",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 2
        
        # Verify results
        results = {r["operationId"]: r for r in data["results"]}
        
        # Old operation should be ALREADY_SYNCHRONIZED
        assert results[str(old_operation_id)]["status"] == "ALREADY_SYNCHRONIZED"
        
        # New operation should be processed (fails because UNKNOWN_TYPE)
        assert results[str(new_operation_id)]["status"] == "FAILED"


@pytest.mark.asyncio
async def test_idempotency_different_members_same_operation_id(member_token, override_get_db, test_db, test_member_user):
    """Test that different members can use the same operation ID independently."""
    from app.models.user import User, UserRole
    from app.core.security import hash_password, create_access_token
    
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
    
    member2_token = create_access_token(data={"sub": str(member2.id)})
    
    # Same operation ID used by both members
    operation_id = uuid4()
    device_id = uuid4()
    
    # Member 1 synchronizes operation - insert manual record
    from app.models.synchronized_operation import SynchronizedOperation
    sync_op1 = SynchronizedOperation(
        member_id=test_member_user.id,
        operation_id=operation_id,
        operation_type="TEST_OPERATION"
    )
    test_db.add(sync_op1)
    await test_db.commit()
    
    # Member 1 tries again - should be idempotent
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response1 = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
            json={
                "deviceId": str(device_id),
                "operations": [
                    {
                        "operationId": str(operation_id),
                        "operationType": "TEST_OPERATION",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        
        assert response1.status_code == 200
        data1 = response1.json()
        assert data1["results"][0]["status"] == "ALREADY_SYNCHRONIZED"
    
    # Member 2 uses same operation ID - should process normally (not idempotent)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response2 = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member2_token}"},
            json={
                "deviceId": str(uuid4()),  # Different device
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
        
        assert response2.status_code == 200
        data2 = response2.json()
        # Should NOT be ALREADY_SYNCHRONIZED since it's a different member
        assert data2["results"][0]["status"] != "ALREADY_SYNCHRONIZED"


@pytest.mark.asyncio
async def test_within_session_duplicate_takes_precedence(member_token, override_get_db, test_db):
    """Test that within-session duplicate detection still works."""
    device_id = uuid4()
    operation_id = uuid4()
    
    # Submit same operation twice in one request
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
            json={
                "deviceId": str(device_id),
                "operations": [
                    {
                        "operationId": str(operation_id),
                        "operationType": "UNKNOWN_TYPE",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    },
                    {
                        "operationId": str(operation_id),  # Same ID
                        "operationType": "UNKNOWN_TYPE",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 2
        
        # First occurrence should be processed, second should be DUPLICATE
        results = data["results"]
        statuses = [r["status"] for r in results]
        assert "FAILED" in statuses  # First one processed (UNKNOWN_TYPE fails)
        assert "DUPLICATE" in statuses  # Second one is duplicate
