"""
Unit tests for security event service.

Tests verify security event recording functionality.
"""

import pytest
from uuid import uuid4
from sqlalchemy import select

from app.services.security_event_service import create_security_event
from app.models.spoofing_event import SpoofingEvent
from app.models.attendance import AttendanceRecord


@pytest.mark.asyncio
async def test_create_security_event_with_all_fields(test_db, test_member_user, test_session):
    """Test creating a security event with all fields populated."""
    user_id = test_member_user.id
    
    # Create a valid AttendanceRecord to satisfy foreign key constraint
    attendance = AttendanceRecord(
        id=uuid4(),
        session_id=test_session.id,
        member_id=test_member_user.id,
        latitude=17.385044,
        longitude=78.486671,
        gps_accuracy_meters=10.0,
        distance_meters=50.0,
        photo_path="test_photo.jpg"
    )
    test_db.add(attendance)
    await test_db.commit()
    await test_db.refresh(attendance)
    
    attendance_id = attendance.id
    event_id = test_session.id
    device_info = {"device_id": str(uuid4()), "platform": "Android"}
    location_data = {"latitude": 17.385044, "longitude": 78.486671}
    
    event = await create_security_event(
        db=test_db,
        user_id=user_id,
        detection_type="UNAUTHORIZED_PHOTO_ACCESS",
        description="Test security event",
        device_information=device_info,
        attendance_id=attendance_id,
        event_id=event_id,
        location_snapshot=location_data,
        confidence=0.95
    )
    
    assert event.id is not None
    assert event.user_id == user_id
    assert event.detection_type == "UNAUTHORIZED_PHOTO_ACCESS"
    assert event.description == "Test security event"
    assert event.device_information == device_info
    assert event.attendance_id == attendance_id
    assert event.event_id == event_id
    assert event.location_snapshot == location_data
    assert float(event.confidence) == 0.95
    assert event.created_at is not None


@pytest.mark.asyncio
async def test_create_security_event_minimal_fields(test_db, test_member_user):
    """Test creating a security event with only required fields."""
    user_id = test_member_user.id
    
    event = await create_security_event(
        db=test_db,
        user_id=user_id,
        detection_type="PATH_TRAVERSAL_ATTEMPT",
        description="Attempted path traversal"
    )
    
    assert event.id is not None
    assert event.user_id == user_id
    assert event.detection_type == "PATH_TRAVERSAL_ATTEMPT"
    assert event.description == "Attempted path traversal"
    assert event.device_information is None
    assert event.attendance_id is None
    assert event.event_id is None
    assert event.location_snapshot is None
    assert event.confidence is None
    assert event.created_at is not None


@pytest.mark.asyncio
async def test_security_event_persisted_in_database(test_db, test_member_user):
    """Test that security events are properly persisted."""
    user_id = test_member_user.id
    
    created_event = await create_security_event(
        db=test_db,
        user_id=user_id,
        detection_type="INVALID_PHOTO_REFERENCE",
        description="Invalid photo reference used"
    )
    
    # Query the database to verify persistence
    result = await test_db.execute(
        select(SpoofingEvent).where(SpoofingEvent.id == created_event.id)
    )
    retrieved_event = result.scalar_one_or_none()
    
    assert retrieved_event is not None
    assert retrieved_event.id == created_event.id
    assert retrieved_event.user_id == user_id
    assert retrieved_event.detection_type == "INVALID_PHOTO_REFERENCE"
    assert retrieved_event.description == "Invalid photo reference used"


@pytest.mark.asyncio
async def test_multiple_security_events_for_same_user(test_db, test_member_user):
    """Test that multiple security events can be created for the same user."""
    user_id = test_member_user.id
    
    event1 = await create_security_event(
        db=test_db,
        user_id=user_id,
        detection_type="PATH_TRAVERSAL_ATTEMPT",
        description="First suspicious activity"
    )
    
    event2 = await create_security_event(
        db=test_db,
        user_id=user_id,
        detection_type="UNAUTHORIZED_PHOTO_ACCESS",
        description="Second suspicious activity"
    )
    
    # Both events should be persisted
    result = await test_db.execute(
        select(SpoofingEvent).where(SpoofingEvent.user_id == user_id)
    )
    events = result.scalars().all()
    
    assert len(events) == 2
    assert {e.detection_type for e in events} == {"PATH_TRAVERSAL_ATTEMPT", "UNAUTHORIZED_PHOTO_ACCESS"}
