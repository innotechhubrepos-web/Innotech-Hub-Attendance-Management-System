"""
Integration tests for security event recording for suspicious photo usage.

Tests verify that:
1. Unauthorized/another-member photo reference creates security event and is rejected
2. Invalid/non-existent photo reference creates security event and is rejected
3. Path traversal/security violation creates security event and is rejected
4. Legitimate valid photo reference succeeds without creating suspicious event
"""

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import uuid4
import io

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.spoofing_event import SpoofingEvent
from app.models.session import Session, SessionStatus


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
async def member2_user(test_db):
    """Create a second test member user."""
    from app.models.user import User
    from app.core.security import hash_password
    
    user = User(
        id=uuid4(),
        full_name="Test Member 2",
        email="member2@test.com",
        password_hash=hash_password("MemberPass123!"),
        role="member"
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest.fixture
async def member2_token(member2_user):
    """Create JWT token for second member user."""
    token = create_access_token(data={"sub": str(member2_user.id)})
    return token


@pytest.fixture
async def override_get_db(test_db):
    """Override get_db dependency to use test database."""
    async def _override_get_db():
        yield test_db
    
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
async def open_test_session(test_db, test_session):
    """Ensure security-event CHECK_IN tests use an open session."""
    from datetime import datetime, timedelta, timezone
    
    # Force session to be clearly within valid time window
    now = datetime.now(timezone.utc)
    test_session.start_time = now - timedelta(hours=1)  # Started 1 hour ago
    test_session.end_time = now + timedelta(hours=5)     # Ends in 5 hours
    test_session.status = SessionStatus.OPEN
    await test_db.commit()
    await test_db.refresh(test_session)


@pytest.mark.asyncio
async def test_unauthorized_photo_access_creates_security_event(
    test_db: AsyncSession,
    member_token: str,
    member2_token: str,
    test_member_user,
    member2_user,
    test_session: Session,
    override_get_db
):
    """Test that using another member's photo creates security event and is rejected."""
    device_id = str(uuid4())
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Member 1 uploads a photo
        photo_content = b"fake_jpeg_content_member1"
        files = {"photo": ("attendance.jpg", io.BytesIO(photo_content), "image/jpeg")}
        data = {"device_id": device_id}
        
        upload_response = await client.post(
            "/attendance/photos",
            headers={"Authorization": f"Bearer {member_token}"},
            files=files,
            data=data
        )
        assert upload_response.status_code == 201
        photo_reference = upload_response.json()["photo_reference"]
        
        # Get security event count before suspicious attempt
        events_before = await test_db.execute(
            select(SpoofingEvent).where(
                SpoofingEvent.user_id == member2_user.id,
                SpoofingEvent.detection_type == "UNAUTHORIZED_PHOTO_ACCESS"
            )
        )
        count_before = len(events_before.scalars().all())
        
        # Member 2 tries to use Member 1's photo via sync
        sync_payload = {
            "deviceId": device_id,
            "lastSyncAt": None,
            "operations": [
                {
                    "operationId": str(uuid4()),
                    "operationType": "CHECK_IN",
                    "createdAt": "2026-09-07T10:00:00Z",
                    "payload": {
                        "sessionId": str(test_session.id),
                        "latitude": 17.385044,
                        "longitude": 78.486671,
                        "gpsAccuracyMeters": 10.0,
                        "photoReference": photo_reference
                    }
                }
            ]
        }
        
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member2_token}"},
            json=sync_payload
        )
        
        # Operation should fail
        assert response.status_code == 200
        result = response.json()
        assert result["failed"] == 1
        assert result["successful"] == 0
        assert result["results"][0]["errorCode"] == "PHOTO_FORBIDDEN"
        
        # Verify security event was created
        events_after = await test_db.execute(
            select(SpoofingEvent).where(
                SpoofingEvent.user_id == member2_user.id,
                SpoofingEvent.detection_type == "UNAUTHORIZED_PHOTO_ACCESS"
            ).order_by(SpoofingEvent.created_at.desc())
        )
        events_list = events_after.scalars().all()
        assert len(events_list) == count_before + 1
        
        event = events_list[0]
        assert event.detection_type == "UNAUTHORIZED_PHOTO_ACCESS"
        assert "another member" in event.description.lower()
        assert photo_reference in event.description


@pytest.mark.asyncio
async def test_invalid_photo_reference_creates_security_event(
    test_db: AsyncSession,
    member_token: str,
    test_member_user,
    test_session: Session,
    override_get_db
):
    """Test that using non-existent photo creates security event and is rejected."""
    device_id = str(uuid4())
    fake_photo_reference = "media/attendance/nonexistent_photo.jpg"
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Get security event count before suspicious attempt
        events_before = await test_db.execute(
            select(SpoofingEvent).where(
                SpoofingEvent.user_id == test_member_user.id,
                SpoofingEvent.detection_type == "INVALID_PHOTO_REFERENCE"
            )
        )
        count_before = len(events_before.scalars().all())
        
        # Try to use non-existent photo reference
        sync_payload = {
            "deviceId": device_id,
            "lastSyncAt": None,
            "operations": [
                {
                    "operationId": str(uuid4()),
                    "operationType": "CHECK_IN",
                    "createdAt": "2026-09-07T10:00:00Z",
                    "payload": {
                        "sessionId": str(test_session.id),
                        "latitude": 17.385044,
                        "longitude": 78.486671,
                        "gpsAccuracyMeters": 10.0,
                        "photoReference": fake_photo_reference
                    }
                }
            ]
        }
        
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
            json=sync_payload
        )
        
        # Operation should fail
        assert response.status_code == 200
        result = response.json()
        assert result["failed"] == 1
        assert result["successful"] == 0
        assert result["results"][0]["errorCode"] == "PHOTO_NOT_FOUND"
        
        # Verify security event was created
        events_after = await test_db.execute(
            select(SpoofingEvent).where(
                SpoofingEvent.user_id == test_member_user.id,
                SpoofingEvent.detection_type == "INVALID_PHOTO_REFERENCE"
            ).order_by(SpoofingEvent.created_at.desc())
        )
        events_list = events_after.scalars().all()
        assert len(events_list) == count_before + 1
        
        event = events_list[0]
        assert event.detection_type == "INVALID_PHOTO_REFERENCE"
        assert "non-existent" in event.description.lower()
        assert fake_photo_reference in event.description


@pytest.mark.asyncio
async def test_path_traversal_creates_security_event(
    test_db: AsyncSession,
    member_token: str,
    test_member_user,
    test_session: Session,
    override_get_db
):
    """Test that path traversal attempt creates security event and is rejected."""
    device_id = str(uuid4())
    malicious_path = "../../../etc/passwd"
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Get security event count before suspicious attempt
        events_before = await test_db.execute(
            select(SpoofingEvent).where(
                SpoofingEvent.user_id == test_member_user.id,
                SpoofingEvent.detection_type == "PATH_TRAVERSAL_ATTEMPT"
            )
        )
        count_before = len(events_before.scalars().all())
        
        # Try to use malicious path
        sync_payload = {
            "deviceId": device_id,
            "lastSyncAt": None,
            "operations": [
                {
                    "operationId": str(uuid4()),
                    "operationType": "CHECK_IN",
                    "createdAt": "2026-09-07T10:00:00Z",
                    "payload": {
                        "sessionId": str(test_session.id),
                        "latitude": 17.385044,
                        "longitude": 78.486671,
                        "gpsAccuracyMeters": 10.0,
                        "photoReference": malicious_path
                    }
                }
            ]
        }
        
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
            json=sync_payload
        )
        
        # Operation should fail
        assert response.status_code == 200
        result = response.json()
        assert result["failed"] == 1
        assert result["successful"] == 0
        assert result["results"][0]["errorCode"] == "INVALID_PHOTO_REFERENCE"
        
        # Verify security event was created
        events_after = await test_db.execute(
            select(SpoofingEvent).where(
                SpoofingEvent.user_id == test_member_user.id,
                SpoofingEvent.detection_type == "PATH_TRAVERSAL_ATTEMPT"
            ).order_by(SpoofingEvent.created_at.desc())
        )
        events_list = events_after.scalars().all()
        assert len(events_list) == count_before + 1
        
        event = events_list[0]
        assert event.detection_type == "PATH_TRAVERSAL_ATTEMPT"
        assert "invalid photo reference path" in event.description.lower()


@pytest.mark.asyncio
async def test_legitimate_photo_no_security_event(
    test_db: AsyncSession,
    member_token: str,
    test_member_user,
    test_session: Session,
    override_get_db
):
    """Test that legitimate valid photo reference succeeds without creating suspicious event."""
    device_id = str(uuid4())
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Upload a legitimate photo
        photo_content = b"fake_jpeg_content_legitimate"
        files = {"photo": ("attendance.jpg", io.BytesIO(photo_content), "image/jpeg")}
        data = {"device_id": device_id}
        
        upload_response = await client.post(
            "/attendance/photos",
            headers={"Authorization": f"Bearer {member_token}"},
            files=files,
            data=data
        )
        assert upload_response.status_code == 201
        photo_reference = upload_response.json()["photo_reference"]
        
        # Get security event count before legitimate operation
        events_before = await test_db.execute(
            select(SpoofingEvent).where(
                SpoofingEvent.user_id == test_member_user.id
            )
        )
        count_before = len(events_before.scalars().all())
        
        # Use own photo legitimately via sync
        sync_payload = {
            "deviceId": device_id,
            "lastSyncAt": None,
            "operations": [
                {
                    "operationId": str(uuid4()),
                    "operationType": "CHECK_IN",
                    "createdAt": "2026-09-07T10:00:00Z",
                    "payload": {
                        "sessionId": str(test_session.id),
                        "latitude": 17.385044,
                        "longitude": 78.486671,
                        "gpsAccuracyMeters": 10.0,
                        "photoReference": photo_reference
                    }
                }
            ]
        }
        
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
            json=sync_payload
        )
        
        # Operation should succeed
        assert response.status_code == 200
        result = response.json()
        assert result["successful"] == 1, result
        assert result["failed"] == 0
        
        # Verify NO new security events were created
        events_after = await test_db.execute(
            select(SpoofingEvent).where(
                SpoofingEvent.user_id == test_member_user.id
            )
        )
        count_after = len(events_after.scalars().all())
        
        assert count_after == count_before, "Legitimate operation should not create security events"
