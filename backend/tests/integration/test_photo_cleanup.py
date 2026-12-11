"""
Tests for orphan photo cleanup service.

Tests cover:
- Old orphan photos are cleaned up
- Recent orphan photos are retained
- Photos associated with check-ins are retained
- Missing storage files are handled safely
- Cleanup can be run repeatedly without failure
"""

import io
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select

from app.main import app
from app.models.attendance import AttendanceRecord, AttendanceStatus
from app.models.attendance_photo_upload import AttendancePhotoUpload
from app.services.photo_cleanup_service import cleanup_orphan_photos, get_orphan_photos_count


@pytest.mark.asyncio
async def test_cleanup_old_orphan_photo(test_db, test_member_user):
    """Test that old orphaned photos are cleaned up."""
    # Create an old orphaned photo upload
    old_time = datetime.now(timezone.utc) - timedelta(hours=48)
    upload_id = uuid4()
    photo_ref = f"media/attendance/test/{upload_id}.jpg"
    
    # Create the directory and file
    os.makedirs("media/attendance/test", exist_ok=True)
    with open(photo_ref, "wb") as f:
        f.write(b"fake-photo-data")
    
    # Create tracking record
    upload = AttendancePhotoUpload(
        id=upload_id,
        member_id=test_member_user.id,
        device_id=uuid4(),
        photo_reference=photo_ref,
        uploaded_at=old_time,
        created_at=old_time,
        associated_checkin_id=None
    )
    test_db.add(upload)
    await test_db.commit()
    
    # Verify file exists before cleanup
    assert Path(photo_ref).exists()
    
    # Run cleanup with 24-hour threshold
    stats = await cleanup_orphan_photos(test_db, orphan_age_hours=24)
    
    # Verify cleanup
    assert stats["orphans_identified"] == 1
    assert stats["files_deleted"] == 1
    assert stats["records_deleted"] == 1
    assert stats["files_not_found"] == 0
    assert len(stats["errors"]) == 0
    
    # Verify file is deleted
    assert not Path(photo_ref).exists()
    
    # Verify database record is deleted
    result = await test_db.execute(
        select(AttendancePhotoUpload).where(AttendancePhotoUpload.id == upload_id)
    )
    assert result.scalar_one_or_none() is None


@pytest.mark.asyncio
async def test_cleanup_retains_recent_orphan(test_db, test_member_user):
    """Test that recent orphaned photos are NOT cleaned up."""
    # Create a recent orphaned photo upload
    recent_time = datetime.now(timezone.utc) - timedelta(hours=12)
    upload_id = uuid4()
    photo_ref = f"media/attendance/test/{upload_id}.jpg"
    
    # Create the directory and file
    os.makedirs("media/attendance/test", exist_ok=True)
    with open(photo_ref, "wb") as f:
        f.write(b"fake-photo-data")
    
    # Create tracking record
    upload = AttendancePhotoUpload(
        id=upload_id,
        member_id=test_member_user.id,
        device_id=uuid4(),
        photo_reference=photo_ref,
        uploaded_at=recent_time,
        created_at=recent_time,
        associated_checkin_id=None
    )
    test_db.add(upload)
    await test_db.commit()
    
    # Run cleanup with 24-hour threshold
    stats = await cleanup_orphan_photos(test_db, orphan_age_hours=24)
    
    # Verify nothing was cleaned
    assert stats["orphans_identified"] == 0
    assert stats["files_deleted"] == 0
    assert stats["records_deleted"] == 0
    
    # Verify file still exists
    assert Path(photo_ref).exists()
    
    # Verify database record still exists
    result = await test_db.execute(
        select(AttendancePhotoUpload).where(AttendancePhotoUpload.id == upload_id)
    )
    assert result.scalar_one_or_none() is not None
    
    # Cleanup
    os.remove(photo_ref)


@pytest.mark.asyncio
async def test_cleanup_retains_associated_photo(test_db, test_member_user, test_session):
    """Test that photos associated with check-ins are NOT cleaned up."""
    # Create an old photo upload that IS associated
    old_time = datetime.now(timezone.utc) - timedelta(hours=48)
    upload_id = uuid4()
    photo_ref = f"media/attendance/test/{upload_id}.jpg"
    
    # Create the directory and file
    os.makedirs("media/attendance/test", exist_ok=True)
    with open(photo_ref, "wb") as f:
        f.write(b"fake-photo-data")
    
    # Create attendance record
    attendance = AttendanceRecord(
        session_id=test_session.id,
        member_id=test_member_user.id,
        latitude=11.0165,
        longitude=76.9560,
        gps_accuracy_meters=10.0,
        distance_meters=5.0,
        photo_path=photo_ref,
        final_status=AttendanceStatus.PRESENT
    )
    test_db.add(attendance)
    await test_db.flush()
    
    # Create tracking record with association
    upload = AttendancePhotoUpload(
        id=upload_id,
        member_id=test_member_user.id,
        device_id=uuid4(),
        photo_reference=photo_ref,
        uploaded_at=old_time,
        created_at=old_time,
        associated_checkin_id=attendance.id
    )
    test_db.add(upload)
    await test_db.commit()
    
    # Run cleanup
    stats = await cleanup_orphan_photos(test_db, orphan_age_hours=24)
    
    # Verify nothing was cleaned (photo is associated)
    assert stats["orphans_identified"] == 0
    assert stats["files_deleted"] == 0
    assert stats["records_deleted"] == 0
    
    # Verify file still exists
    assert Path(photo_ref).exists()
    
    # Verify database record still exists
    result = await test_db.execute(
        select(AttendancePhotoUpload).where(AttendancePhotoUpload.id == upload_id)
    )
    assert result.scalar_one_or_none() is not None
    
    # Cleanup
    os.remove(photo_ref)


@pytest.mark.asyncio
async def test_cleanup_handles_missing_file(test_db, test_member_user):
    """Test that cleanup handles missing storage files gracefully."""
    # Create an old orphaned photo upload without creating the file
    old_time = datetime.now(timezone.utc) - timedelta(hours=48)
    upload_id = uuid4()
    photo_ref = f"media/attendance/test/{upload_id}.jpg"
    
    # Create tracking record but NO file
    upload = AttendancePhotoUpload(
        id=upload_id,
        member_id=test_member_user.id,
        device_id=uuid4(),
        photo_reference=photo_ref,
        uploaded_at=old_time,
        created_at=old_time,
        associated_checkin_id=None
    )
    test_db.add(upload)
    await test_db.commit()
    
    # Run cleanup
    stats = await cleanup_orphan_photos(test_db, orphan_age_hours=24)
    
    # Verify cleanup handled missing file
    assert stats["orphans_identified"] == 1
    assert stats["files_deleted"] == 0
    assert stats["files_not_found"] == 1
    assert stats["records_deleted"] == 1
    assert len(stats["errors"]) == 0
    
    # Verify database record is deleted even though file was missing
    result = await test_db.execute(
        select(AttendancePhotoUpload).where(AttendancePhotoUpload.id == upload_id)
    )
    assert result.scalar_one_or_none() is None


@pytest.mark.asyncio
async def test_cleanup_idempotent(test_db, test_member_user):
    """Test that cleanup can be run repeatedly without failure."""
    # Create an old orphaned photo upload
    old_time = datetime.now(timezone.utc) - timedelta(hours=48)
    upload_id = uuid4()
    photo_ref = f"media/attendance/test/{upload_id}.jpg"
    
    # Create the directory and file
    os.makedirs("media/attendance/test", exist_ok=True)
    with open(photo_ref, "wb") as f:
        f.write(b"fake-photo-data")
    
    # Create tracking record
    upload = AttendancePhotoUpload(
        id=upload_id,
        member_id=test_member_user.id,
        device_id=uuid4(),
        photo_reference=photo_ref,
        uploaded_at=old_time,
        created_at=old_time,
        associated_checkin_id=None
    )
    test_db.add(upload)
    await test_db.commit()
    
    # Run cleanup first time
    stats1 = await cleanup_orphan_photos(test_db, orphan_age_hours=24)
    assert stats1["orphans_identified"] == 1
    assert stats1["records_deleted"] == 1
    
    # Run cleanup second time (should find nothing)
    stats2 = await cleanup_orphan_photos(test_db, orphan_age_hours=24)
    assert stats2["orphans_identified"] == 0
    assert stats2["records_deleted"] == 0
    assert len(stats2["errors"]) == 0
    
    # Run cleanup third time (still should be safe)
    stats3 = await cleanup_orphan_photos(test_db, orphan_age_hours=24)
    assert stats3["orphans_identified"] == 0
    assert stats3["records_deleted"] == 0
    assert len(stats3["errors"]) == 0


@pytest.mark.asyncio
async def test_get_orphan_count(test_db, test_member_user):
    """Test getting orphan count without deleting."""
    # Create two old orphans
    old_time = datetime.now(timezone.utc) - timedelta(hours=48)
    
    for i in range(2):
        upload_id = uuid4()
        photo_ref = f"media/attendance/test/{upload_id}.jpg"
        
        upload = AttendancePhotoUpload(
            id=upload_id,
            member_id=test_member_user.id,
            device_id=uuid4(),
            photo_reference=photo_ref,
            uploaded_at=old_time,
            created_at=old_time,
            associated_checkin_id=None
        )
        test_db.add(upload)
    
    await test_db.commit()
    
    # Get count
    count = await get_orphan_photos_count(test_db, orphan_age_hours=24)
    assert count == 2
    
    # Verify records still exist
    result = await test_db.execute(select(AttendancePhotoUpload))
    assert len(result.scalars().all()) == 2


@pytest.mark.asyncio
async def test_cleanup_api_requires_auth(test_db):
    """Test that cleanup API requires authentication."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Unauthenticated should be 401
        response = await client.post(
            "/admin/cleanup/orphan-photos"
        )
        assert response.status_code in [401, 403]


@pytest.mark.asyncio
async def test_cleanup_api_executes_cleanup(test_db, test_member_user, test_admin_user):
    """Test that cleanup API actually performs cleanup."""
    from app.core.security import create_access_token
    from app.core.database import get_db
    
    # Override get_db for this test
    async def override_get_db():
        yield test_db
    
    from app.main import app
    app.dependency_overrides[get_db] = override_get_db
    
    # Generate admin token
    admin_token = create_access_token({"sub": str(test_admin_user.id)})
    
    # Create an old orphaned photo
    old_time = datetime.now(timezone.utc) - timedelta(hours=48)
    upload_id = uuid4()
    photo_ref = f"media/attendance/test/{upload_id}.jpg"
    
    # Create the directory and file
    os.makedirs("media/attendance/test", exist_ok=True)
    with open(photo_ref, "wb") as f:
        f.write(b"fake-photo-data")
    
    # Create tracking record
    upload = AttendancePhotoUpload(
        id=upload_id,
        member_id=test_member_user.id,
        device_id=uuid4(),
        photo_reference=photo_ref,
        uploaded_at=old_time,
        created_at=old_time,
        associated_checkin_id=None
    )
    test_db.add(upload)
    await test_db.commit()
    
    # Call cleanup API
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/admin/cleanup/orphan-photos?orphan_age_hours=24",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["orphans_identified"] == 1
        assert data["files_deleted"] == 1
        assert data["records_deleted"] == 1
    
    # Verify file is deleted
    assert not Path(photo_ref).exists()
    
    # Clean up override
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_cleanup_multiple_orphans(test_db, test_member_user):
    """Test cleanup with multiple orphaned photos."""
    # Create 5 old orphans
    old_time = datetime.now(timezone.utc) - timedelta(hours=48)
    upload_ids = []
    
    for i in range(5):
        upload_id = uuid4()
        photo_ref = f"media/attendance/test/{upload_id}.jpg"
        
        # Create file
        os.makedirs("media/attendance/test", exist_ok=True)
        with open(photo_ref, "wb") as f:
            f.write(b"fake-photo-data")
        
        # Create tracking record
        upload = AttendancePhotoUpload(
            id=upload_id,
            member_id=test_member_user.id,
            device_id=uuid4(),
            photo_reference=photo_ref,
            uploaded_at=old_time,
            created_at=old_time,
            associated_checkin_id=None
        )
        test_db.add(upload)
        upload_ids.append(upload_id)
    
    await test_db.commit()
    
    # Run cleanup
    stats = await cleanup_orphan_photos(test_db, orphan_age_hours=24)
    
    # Verify all cleaned up
    assert stats["orphans_identified"] == 5
    assert stats["files_deleted"] == 5
    assert stats["records_deleted"] == 5
    assert len(stats["errors"]) == 0
