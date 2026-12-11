"""
Integration tests for attendance audit logging.

Tests verify that:
1. Successful photo uploads create PHOTO_UPLOADED audit events
2. Unauthorized photo uploads do NOT create audit events
3. Successful offline CHECK_IN creates CHECK_IN audit events (indirectly via existing tests)
4. Failed CHECK_IN operations do NOT create audit events

Note: Full offline/online check-in flow tests already exist in test_attendance_photos_api.py
and test_sync_api.py. These tests focus ONLY on verifying audit logging integration.
"""

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import uuid4

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.activity_history import ActivityHistory, HistoryCategory, ActivityType
from app.models.attendance import AttendanceRecord
from app.models.session import Session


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
async def test_successful_photo_upload_creates_audit(
    test_db: AsyncSession,
    member_token: str,
    test_member_user,
    override_get_db
):
    """Test that successful photo upload creates PHOTO_UPLOADED audit event."""
    device_id = str(uuid4())
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Create a valid photo file
        photo_content = b"fake_jpeg_content_for_testing"
        files = {"photo": ("attendance.jpg", photo_content, "image/jpeg")}
        data = {"device_id": device_id}
        
        response = await client.post(
            "/attendance/photos",
            headers={"Authorization": f"Bearer {member_token}"},
            files=files,
            data=data
        )
        
        assert response.status_code == 201
        result = response.json()
        assert "photo_reference" in result
        assert "upload_id" in result
        
        # Verify audit event was created
        audit_result = await test_db.execute(
            select(ActivityHistory).where(
                ActivityHistory.category == HistoryCategory.ATTENDANCE,
                ActivityHistory.activity_type == ActivityType.PHOTO_UPLOADED
            ).order_by(ActivityHistory.created_at.desc())
        )
        audit_record = audit_result.scalar_one_or_none()
        
        assert audit_record is not None
        assert audit_record.title == "Attendance Photo Uploaded"
        assert "offline check-in" in audit_record.description.lower()
        assert audit_record.extra_data is not None
        assert audit_record.extra_data["photo_reference"] == result["photo_reference"]
        assert audit_record.extra_data["upload_id"] == result["upload_id"]
        assert "device_id" in audit_record.extra_data


@pytest.mark.asyncio
async def test_unauthorized_photo_upload_no_audit(
    test_db: AsyncSession,
    override_get_db
):
    """Test that unauthorized photo upload does NOT create audit event."""
    device_id = str(uuid4())
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Get initial audit count
        count_before = await test_db.execute(
            select(ActivityHistory).where(
                ActivityHistory.activity_type == ActivityType.PHOTO_UPLOADED
            )
        )
        count_before = len(count_before.scalars().all())
        
        # Try to upload without authentication
        photo_content = b"fake_jpeg_content_for_testing"
        files = {"photo": ("attendance.jpg", photo_content, "image/jpeg")}
        data = {"device_id": device_id}
        
        response = await client.post(
            "/attendance/photos",
            files=files,
            data=data
        )
        
        # Should be unauthorized
        assert response.status_code in [401, 403]
        
        # Verify no new audit event was created
        count_after = await test_db.execute(
            select(ActivityHistory).where(
                ActivityHistory.activity_type == ActivityType.PHOTO_UPLOADED
            )
        )
        count_after = len(count_after.scalars().all())
        
        assert count_after == count_before


@pytest.mark.asyncio
async def test_failed_checkin_no_audit(
    test_db: AsyncSession,
    member_token: str,
    override_get_db
):
    """Test that failed CHECK_IN does NOT create audit event."""
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Get initial CHECK_IN audit count
        count_before = await test_db.execute(
            select(ActivityHistory).where(
                ActivityHistory.activity_type == ActivityType.CHECK_IN
            )
        )
        count_before = len(count_before.scalars().all())
        
        # Try to check-in to non-existent session via sync
        fake_session_id = str(uuid4())
        device_id = str(uuid4())
        sync_payload = {
            "deviceId": device_id,
            "lastSyncAt": None,
            "operations": [
                {
                    "operationId": str(uuid4()),
                    "operationType": "CHECK_IN",
                    "createdAt": "2026-09-06T10:00:00Z",
                    "payload": {
                        "sessionId": fake_session_id,
                        "latitude": 0.0,
                        "longitude": 0.0,
                        "gpsAccuracyMeters": 10.0,
                        "photoReference": "fake_reference"
                    }
                }
            ]
        }
        
        response = await client.post(
            "/sync",
            headers={"Authorization": f"Bearer {member_token}"},
            json=sync_payload
        )
        
        # Should succeed at sync level but fail the operation
        assert response.status_code == 200
        result = response.json()
        assert result["failed"] >= 1  # Operation should fail
        
        # Verify no new CHECK_IN audit event was created
        count_after = await test_db.execute(
            select(ActivityHistory).where(
                ActivityHistory.activity_type == ActivityType.CHECK_IN
            )
        )
        count_after = len(count_after.scalars().all())
        
        assert count_after == count_before
