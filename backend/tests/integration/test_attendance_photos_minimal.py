"""Minimal tests for offline CHECK_IN - photo upload and synchronization."""

import io
import pytest
from uuid import uuid4
from fastapi import status
from httpx import AsyncClient, ASGITransport
from datetime import datetime, timezone, timedelta

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token, hash_password
from app.models.user import User
from app.models.session import Session, SessionStatus, BoundaryType


@pytest.fixture
async def admin_token(test_admin_user):
    """Create JWT token for admin user."""
    return create_access_token(data={"sub": str(test_admin_user.id)})


@pytest.fixture
async def member_token(test_member_user):
    """Create JWT token for member user."""
    return create_access_token(data={"sub": str(test_member_user.id)})


@pytest.fixture
async def test_session_open(test_db, test_admin_user):
    """Create an open test session."""
    now = datetime.now(timezone.utc)
    session = Session(
        id=uuid4(),
        title="Open Test Session",
        purpose="For testing",
        date=now.date(),
        start_time=now - timedelta(minutes=5),
        end_time=now + timedelta(hours=3),
        grace_period_minutes=10,
        boundary_type=BoundaryType.GEOJSON,
        geojson={
            "type": "Polygon",
            "coordinates": [[
                [76.9558, 11.0168],
                [76.9568, 11.0168],
                [76.9568, 11.0158],
                [76.9558, 11.0158],
                [76.9558, 11.0168],
            ]],
        },
        captured_points=None,
        gps_update_interval=15,
        outside_grace_period=15,
        auto_timeout_minutes=30,
        status=SessionStatus.OPEN,
        created_by=test_admin_user.id
    )
    test_db.add(session)
    await test_db.commit()
    await test_db.refresh(session)
    return session


@pytest.fixture
async def override_get_db(test_db):
    """Override get_db dependency to use test database."""
    async def _override_get_db():
        yield test_db
    
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_photo_upload_success(member_token, override_get_db):
    """Test successful photo upload."""
    photo_content = b"fake-jpeg-content"
    device_id = str(uuid4())
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/attendance/photos",
            files={"photo": ("photo.jpg", io.BytesIO(photo_content), "image/jpeg")},
            data={"device_id": device_id},
            headers={"Authorization": f"Bearer {member_token}"}
        )
    
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert "photo_reference" in data
    assert data["photo_reference"].startswith("media/attendance/")


@pytest.mark.asyncio
async def test_photo_upload_unauthorized(override_get_db):
    """Test photo upload without auth fails."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/attendance/photos",
            files={"photo": ("photo.jpg", io.BytesIO(b"test"), "image/jpeg")},
            data={"device_id": str(uuid4())}
        )
    
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.asyncio
async def test_checkin_sync_with_photo_reference(member_token, test_session_open, override_get_db):
    """Test CHECK_IN synchronization with valid photo reference."""
    # Upload photo first
    device_id = str(uuid4())
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        upload_response = await client.post(
            "/attendance/photos",
            files={"photo": ("photo.jpg", io.BytesIO(b"fake-jpeg"), "image/jpeg")},
            data={"device_id": device_id},
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert upload_response.status_code == 201
        photo_reference = upload_response.json()["photo_reference"]
        
        # Sync CHECK_IN with photo reference
        sync_payload = {
            "deviceId": device_id,
            "lastSyncAt": None,
            "operations": [{
                "operationId": str(uuid4()),
                "operationType": "CHECK_IN",
                "createdAt": "2026-09-06T10:00:00Z",
                "payload": {
                    "sessionId": str(test_session_open.id),
                    "latitude": 11.0165,
                    "longitude": 76.9560,
                    "gpsAccuracyMeters": 10.0,
                    "photoReference": photo_reference
                }
            }]
        }
        
        sync_response = await client.post(
            "/sync",
            json=sync_payload,
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert sync_response.status_code == 200
        data = sync_response.json()
        print(f"Sync response: {data}")
        if data["failed"] > 0:
            print(f"Failed reason: {data['results'][0]}")
        assert data["successful"] == 1
        assert data["failed"] == 0


@pytest.mark.asyncio
async def test_checkin_sync_missing_photo_reference(member_token, test_session_open, override_get_db):
    """Test CHECK_IN sync without photo reference fails."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        sync_payload = {
            "deviceId": str(uuid4()),
            "lastSyncAt": None,
            "operations": [{
                "operationId": str(uuid4()),
                "operationType": "CHECK_IN",
                "createdAt": "2026-09-06T10:00:00Z",
                "payload": {
                    "sessionId": str(test_session_open.id),
                    "latitude": 11.0165,
                    "longitude": 76.9560,
                    "gpsAccuracyMeters": 10.0
                }
            }]
        }
        
        response = await client.post(
            "/sync",
            json=sync_payload,
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["failed"] == 1
        assert "photoReference" in data["results"][0]["reason"]
