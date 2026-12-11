"""Integration tests for synchronization API."""

import pytest
from httpx import AsyncClient, ASGITransport
from uuid import uuid4
from datetime import datetime, timezone

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token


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
async def test_sync_endpoint_requires_auth(override_get_db):
    """Test that sync endpoint requires authentication."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/sync",
            json={
                "deviceId": str(uuid4()),
                "operations": [{"operationId": str(uuid4()), "operationType": "TEST", "createdAt": datetime.now(timezone.utc).isoformat(), "payload": {}}]
            }
        )
        # FastAPI returns 403 when no authorization header is provided with HTTPBearer
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_sync_empty_queue_rejected(member_token, override_get_db):
    """Test that empty synchronization queue is rejected by Pydantic validation."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
            json={
                "deviceId": str(uuid4()),
                "operations": []
            }
        )
        assert response.status_code == 422
        data = response.json()
        # Pydantic validation error format
        assert "detail" in data


@pytest.mark.asyncio
async def test_sync_invalid_device_id(member_token, override_get_db):
    """Test that invalid device ID is rejected."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
            json={
                "deviceId": "not-a-uuid",
                "operations": [
                    {
                        "operationId": str(uuid4()),
                        "operationType": "ACTIVITY_PROGRESS",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        assert response.status_code == 422


@pytest.mark.asyncio
async def test_sync_unknown_operation_type(member_token, override_get_db):
    """Test that unknown operation types are handled gracefully."""
    operation_id = str(uuid4())
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
            json={
                "deviceId": str(uuid4()),
                "operations": [
                    {
                        "operationId": operation_id,
                        "operationType": "UNKNOWN_OPERATION",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 1
        assert data["successful"] == 0
        assert data["failed"] == 1
        assert len(data["results"]) == 1
        assert data["results"][0]["operationId"] == operation_id
        assert data["results"][0]["status"] == "FAILED"


@pytest.mark.asyncio
async def test_sync_check_in_requires_photo_reference(member_token, override_get_db):
    """Test that CHECK_IN operation requires photoReference field."""
    operation_id = str(uuid4())
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
            json={
                "deviceId": str(uuid4()),
                "operations": [
                    {
                        "operationId": operation_id,
                        "operationType": "CHECK_IN",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {
                            "sessionId": str(uuid4()),
                            "latitude": 11.0168,
                            "longitude": 76.9558,
                            "gpsAccuracyMeters": 10.0
                            # Missing photoReference
                        }
                    }
                ]
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 1
        assert data["failed"] == 1
        assert data["results"][0]["status"] == "FAILED"
        assert "photoreference" in data["results"][0].get("reason", "").lower()


@pytest.mark.asyncio
async def test_sync_status_endpoint(member_token, override_get_db):
    """Test synchronization status endpoint."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/sync/status",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "syncState" in data
        assert data["status"] == "ONLINE"


@pytest.mark.asyncio
async def test_sync_admin_cannot_sync(admin_token, override_get_db):
    """Test that admin cannot use sync endpoint (member only)."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "deviceId": str(uuid4()),
                "operations": [
                    {
                        "operationId": str(uuid4()),
                        "operationType": "ACTIVITY_PROGRESS",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_sync_duplicate_operations_handled(member_token, override_get_db):
    """Test that duplicate operations in same sync are handled."""
    operation_id = str(uuid4())
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
            json={
                "deviceId": str(uuid4()),
                "operations": [
                    {
                        "operationId": operation_id,
                        "operationType": "UNKNOWN_OP",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    },
                    {
                        "operationId": operation_id,  # Duplicate
                        "operationType": "UNKNOWN_OP",
                        "createdAt": datetime.now(timezone.utc).isoformat(),
                        "payload": {}
                    }
                ]
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 2
        # First one fails (unknown type), second is duplicate
        assert any(r["status"] == "DUPLICATE" for r in data["results"])
