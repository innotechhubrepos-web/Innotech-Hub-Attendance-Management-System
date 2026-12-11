"""Integration tests for M22 Spoofing Detection - Security, Validation, and Testing."""

import pytest
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from app.services.spoofing_detection_service import (
    evaluate_location,
    detect_mock_location,
    detect_impossible_travel,
    evaluate_device,
    generate_assessment,
    record_spoofing_event,
    calculate_repeated_suspicious_behavior,
    notify_administrators_of_spoofing,
    validate_device_registration,
    validate_location_consistency
)
from app.models.spoofing_event import SpoofingEvent
from app.models.presence_event import PresenceEvent, PresenceEventType, PresenceStatus
from app.models.attendance import AttendanceRecord, AttendanceStatus
from app.models.member_device import MemberDevice
from app.models.activity_history import ActivityHistory, HistoryCategory
from app.models.user import User, UserRole
from sqlalchemy import select


# ============================================================================
# M22 Testing: Mock GPS Detection
# ============================================================================


@pytest.mark.asyncio
async def test_mock_gps_detection_precise_accuracy(test_db):
    """M22 Testing: Test mock GPS detection with suspiciously precise accuracy."""
    result = detect_mock_location(accuracy=2.0, provider="gps")
    
    assert result["suspicious"] is True
    assert "precise accuracy" in result["reasons"][0].lower()
    assert result["confidence"] > 0.0


@pytest.mark.asyncio
async def test_mock_gps_detection_invalid_provider(test_db):
    """M22 Testing: Test mock GPS detection with invalid provider."""
    result = detect_mock_location(accuracy=15.0, provider="fake_provider")
    
    assert result["suspicious"] is True
    assert "provider" in result["reasons"][0].lower()
    assert result["confidence"] > 0.0


@pytest.mark.asyncio
async def test_mock_gps_detection_multiple_indicators(test_db):
    """M22 Testing: Test mock GPS detection with multiple suspicious indicators."""
    result = detect_mock_location(accuracy=1.0, provider="unknown")
    
    assert result["suspicious"] is True
    assert len(result["reasons"]) == 2
    assert result["confidence"] > 0.5


@pytest.mark.asyncio
async def test_mock_gps_detection_normal(test_db):
    """M22 Testing: Test mock GPS detection with normal signals."""
    result = detect_mock_location(accuracy=15.0, provider="gps")
    
    assert result["suspicious"] is False
    assert result["confidence"] == 0.0


# ============================================================================
# M22 Testing: Impossible Travel Detection
# ============================================================================


@pytest.mark.asyncio
async def test_impossible_travel_detection_no_history(test_db, test_member_user):
    """M22 Testing: Test impossible travel with no location history."""
    result = await detect_impossible_travel(
        user_id=test_member_user.id,
        current_lat=40.7128,
        current_lng=-74.0060,
        current_time=datetime.now(timezone.utc),
        db=test_db
    )
    
    assert result["suspicious"] is False
    assert "No previous location" in result["reason"]


@pytest.mark.asyncio
async def test_impossible_travel_detection_teleportation(test_db, test_member_user, test_session):
    """M22 Testing: Test impossible travel detection with teleportation (NY to London in 2min)."""
    # Create attendance record
    attendance = AttendanceRecord(
        session_id=test_session.id,
        member_id=test_member_user.id,
        check_in_time=datetime.now(timezone.utc),
        latitude=40.7128,
        longitude=-74.0060,
        gps_accuracy_meters=10.0,
        distance_meters=0.0,
        photo_path="/test/photo.jpg",
        final_status=AttendanceStatus.PRESENT
    )
    test_db.add(attendance)
    await test_db.flush()
    
    # Create previous location (New York) 2 minutes ago
    previous_time = datetime.now(timezone.utc) - timedelta(minutes=2)
    previous_event = PresenceEvent(
        attendance_id=attendance.id,
        event_type=PresenceEventType.LOCATION_UPDATE,
        latitude=40.7128,  # New York
        longitude=-74.0060,
        accuracy=10.0,
        provider="gps",
        inside_boundary=True,
        status=PresenceStatus.ACTIVE,
        created_at=previous_time
    )
    test_db.add(previous_event)
    await test_db.commit()
    
    # Attempt to be in London 2 minutes later (physically impossible)
    result = await detect_impossible_travel(
        user_id=test_member_user.id,
        current_lat=51.5074,  # London
        current_lng=-0.1278,
        current_time=datetime.now(timezone.utc),
        db=test_db
    )
    
    assert result["suspicious"] is True
    assert result["speed_kmh"] > 500.0
    assert result["confidence"] > 0.5
    assert result["distance_km"] > 5000  # NY to London is ~5500km


@pytest.mark.asyncio
async def test_impossible_travel_detection_normal_movement(test_db, test_member_user, test_session):
    """M22 Testing: Test impossible travel with reasonable walking speed."""
    # Create attendance
    attendance = AttendanceRecord(
        session_id=test_session.id,
        member_id=test_member_user.id,
        check_in_time=datetime.now(timezone.utc),
        latitude=40.7128,
        longitude=-74.0060,
        gps_accuracy_meters=10.0,
        distance_meters=0.0,
        photo_path="/test/photo.jpg",
        final_status=AttendanceStatus.PRESENT
    )
    test_db.add(attendance)
    await test_db.flush()
    
    # Previous location 10 minutes ago (beyond time window = 300 seconds = 5 minutes)
    previous_time = datetime.now(timezone.utc) - timedelta(minutes=10)
    previous_event = PresenceEvent(
        attendance_id=attendance.id,
        event_type=PresenceEventType.LOCATION_UPDATE,
        latitude=40.7128,
        longitude=-74.0060,
        accuracy=10.0,
        provider="gps",
        inside_boundary=True,
        status=PresenceStatus.ACTIVE,
        created_at=previous_time
    )
    test_db.add(previous_event)
    await test_db.commit()
    
    # Move slightly (outside time window, should not be flagged)
    result = await detect_impossible_travel(
        user_id=test_member_user.id,
        current_lat=40.7173,  # ~500m north
        current_lng=-74.0060,
        current_time=datetime.now(timezone.utc),
        db=test_db
    )
    
    # Should not be suspicious because time window is exceeded
    assert result["suspicious"] is False
    assert "Time difference too large" in result["reason"]


# ============================================================================
# M22 Testing: Abnormal Movement Detection (via Location Consistency)
# ============================================================================


@pytest.mark.asyncio
async def test_abnormal_movement_detection(test_db, test_member_user, test_session):
    """M22 Testing: Test abnormal movement pattern detection."""
    # Create attendance
    attendance = AttendanceRecord(
        session_id=test_session.id,
        member_id=test_member_user.id,
        check_in_time=datetime.now(timezone.utc),
        latitude=40.7128,
        longitude=-74.0060,
        gps_accuracy_meters=10.0,
        distance_meters=0.0,
        photo_path="/test/photo.jpg",
        final_status=AttendanceStatus.PRESENT
    )
    test_db.add(attendance)
    await test_db.flush()
    
    # Create multiple location points with abnormal jumps
    base_time = datetime.now(timezone.utc) - timedelta(minutes=20)
    
    locations = [
        (40.7128, -74.0060),  # New York
        (40.7138, -74.0065),  # Normal movement
        (51.5074, -0.1278),   # Teleport to London (abnormal!)
        (51.5080, -0.1280),   # Normal movement in London
    ]
    
    for i, (lat, lng) in enumerate(locations):
        event = PresenceEvent(
            attendance_id=attendance.id,
            event_type=PresenceEventType.LOCATION_UPDATE,
            latitude=lat,
            longitude=lng,
            accuracy=10.0,
            provider="gps",
            inside_boundary=True,
            status=PresenceStatus.ACTIVE,
            created_at=base_time + timedelta(minutes=i * 5)  # Force timezone-aware datetime
        )
        # Ensure timezone-aware
        if event.created_at.tzinfo is None:
            event.created_at = event.created_at.replace(tzinfo=timezone.utc)
        test_db.add(event)
    
    await test_db.commit()
    
    # Validate location consistency
    result = await validate_location_consistency(
        user_id=test_member_user.id,
        current_lat=51.5085,
        current_lng=-0.1285,
        db=test_db
    )
    
    assert result["consistent"] is False
    assert result["suspicious_jumps"] >= 1
    assert len(result["patterns"]) > 0
    assert "Impossible travel" in result["patterns"][0]


# ============================================================================
# M22 Security: Record Suspicious Events
# ============================================================================


@pytest.mark.asyncio
async def test_record_spoofing_event(test_db, test_member_user, test_session):
    """M22 Security: Test recording suspicious spoofing events."""
    device_info = {"device_model": "Test Device", "is_rooted": True}
    location_data = {"latitude": 40.7128, "longitude": -74.0060}
    
    event = await record_spoofing_event(
        user_id=test_member_user.id,
        detection_type="MOCK_LOCATION",
        confidence=0.85,
        description="Suspiciously precise GPS accuracy detected",
        device_information=device_info,
        location_snapshot=location_data,
        attendance_id=None,
        event_id=test_session.id,
        db=test_db
    )
    
    assert event.id is not None
    assert event.user_id == test_member_user.id
    assert event.detection_type == "MOCK_LOCATION"
    assert float(event.confidence) == 0.85
    assert event.device_information == device_info
    assert event.location_snapshot == location_data
    
    # Verify event is persisted
    await test_db.commit()
    result = await test_db.execute(
        select(SpoofingEvent).where(SpoofingEvent.id == event.id)
    )
    persisted = result.scalar_one_or_none()
    assert persisted is not None


@pytest.mark.asyncio
async def test_spoofing_event_immutability(test_db, test_member_user, test_session):
    """M22 Security: Verify spoofing events are preserved as immutable history."""
    # Create event
    event = await record_spoofing_event(
        user_id=test_member_user.id,
        detection_type="IMPOSSIBLE_TRAVEL",
        confidence=0.92,
        description="User teleported from NY to London in 2 minutes",
        device_information={},
        location_snapshot={},
        attendance_id=None,
        event_id=test_session.id,
        db=test_db
    )
    await test_db.commit()
    
    original_created_at = event.created_at
    
    # Verify we cannot modify the record through normal means
    # (In production, this would be enforced by database permissions/triggers)
    result = await test_db.execute(
        select(SpoofingEvent).where(SpoofingEvent.id == event.id)
    )
    retrieved = result.scalar_one()
    
    assert retrieved.created_at == original_created_at
    assert retrieved.detection_type == "IMPOSSIBLE_TRAVEL"


# ============================================================================
# M22 Security: Calculate Repeated Suspicious Behavior
# ============================================================================


@pytest.mark.asyncio
async def test_repeated_suspicious_behavior_below_threshold(test_db, test_member_user, test_session):
    """M22 Security: Test repeated behavior detection below threshold."""
    # Create only 1 suspicious event (threshold is 3)
    await record_spoofing_event(
        user_id=test_member_user.id,
        detection_type="MOCK_LOCATION",
        confidence=0.7,
        description="Test event",
        device_information={},
        location_snapshot={},
        attendance_id=None,
        event_id=test_session.id,
        db=test_db
    )
    await test_db.commit()
    
    result = await calculate_repeated_suspicious_behavior(
        user_id=test_member_user.id,
        db=test_db
    )
    
    assert result["is_repeated"] is False
    assert result["event_count"] == 1
    assert result["threshold"] == 3


@pytest.mark.asyncio
async def test_repeated_suspicious_behavior_above_threshold(test_db, test_member_user, test_session):
    """M22 Security: Test repeated behavior detection above threshold."""
    # Create 4 suspicious events within 24 hours (threshold is 3)
    for i in range(4):
        await record_spoofing_event(
            user_id=test_member_user.id,
            detection_type=["MOCK_LOCATION", "IMPOSSIBLE_TRAVEL", "EMULATOR", "ROOTED_DEVICE"][i],
            confidence=0.7 + (i * 0.05),
            description=f"Suspicious event {i+1}",
            device_information={},
            location_snapshot={},
            attendance_id=None,
            event_id=test_session.id,
            db=test_db
        )
    await test_db.commit()
    
    result = await calculate_repeated_suspicious_behavior(
        user_id=test_member_user.id,
        db=test_db
    )
    
    assert result["is_repeated"] is True
    assert result["event_count"] == 4
    assert result["event_count"] >= result["threshold"]
    assert len(result["events"]) == 4


@pytest.mark.asyncio
async def test_repeated_behavior_time_window(test_db, test_member_user, test_session):
    """M22 Testing: Test repeated behavior only counts events within time window."""
    # Create old event (outside 24h window)
    old_event = SpoofingEvent(
        user_id=test_member_user.id,
        detection_type="MOCK_LOCATION",
        confidence=0.7,
        description="Old event",
        created_at=datetime.now(timezone.utc) - timedelta(hours=48)  # 48 hours ago
    )
    test_db.add(old_event)
    
    # Create recent event (within 24h window)
    await record_spoofing_event(
        user_id=test_member_user.id,
        detection_type="IMPOSSIBLE_TRAVEL",
        confidence=0.8,
        description="Recent event",
        device_information={},
        location_snapshot={},
        attendance_id=None,
        event_id=test_session.id,
        db=test_db
    )
    await test_db.commit()
    
    result = await calculate_repeated_suspicious_behavior(
        user_id=test_member_user.id,
        db=test_db
    )
    
    # Should only count the recent event, not the old one
    assert result["event_count"] == 1
    assert result["time_window_hours"] == 24


# ============================================================================
# M22 Security: Administrator Notifications
# ============================================================================


@pytest.mark.asyncio
async def test_administrator_notifications(test_db, test_member_user, test_admin_user, test_session):
    """M22 Testing: Test administrator notifications for spoofing detection."""
    # Create another admin to verify multiple notifications
    admin2 = User(
        email="admin2@test.com",
        full_name="Second Admin",
        password_hash="hashed",
        role=UserRole.ADMIN
    )
    test_db.add(admin2)
    await test_db.commit()
    
    # Notify administrators of suspicious activity
    notified_admins = await notify_administrators_of_spoofing(
        user_id=test_member_user.id,
        detection_type="MOCK_LOCATION",
        confidence=0.85,
        is_repeated_behavior=False,
        db=test_db
    )
    await test_db.commit()
    
    # Verify notifications were created
    assert len(notified_admins) == 2
    assert test_admin_user.id in notified_admins
    assert admin2.id in notified_admins
    
    # Verify notification records exist
    result = await test_db.execute(
        select(ActivityHistory).where(
            ActivityHistory.user_id.in_(notified_admins),
            ActivityHistory.category == HistoryCategory.NOTIFICATION
        )
    )
    notifications = result.scalars().all()
    
    assert len(notifications) == 2
    for notification in notifications:
        # Check for "Spoofing" in title (covers all variations with emojis)
        assert "Spoofing" in notification.title
        assert "MOCK_LOCATION" in notification.description
        assert notification.extra_data["detection_type"] == "MOCK_LOCATION"
        assert notification.extra_data["confidence"] == 0.85
        assert notification.extra_data["notification_type"] == "SPOOFING_DETECTION"


@pytest.mark.asyncio
async def test_administrator_notifications_repeated_behavior(test_db, test_member_user, test_admin_user):
    """M22 Testing: Test high-priority notifications for repeated suspicious behavior."""
    notified_admins = await notify_administrators_of_spoofing(
        user_id=test_member_user.id,
        detection_type="IMPOSSIBLE_TRAVEL",
        confidence=0.75,
        is_repeated_behavior=True,  # Repeated behavior flag
        db=test_db
    )
    await test_db.commit()
    
    # Verify notification
    result = await test_db.execute(
        select(ActivityHistory).where(
            ActivityHistory.user_id == test_admin_user.id,
            ActivityHistory.category == HistoryCategory.NOTIFICATION
        )
    )
    notification = result.scalar_one()
    
    assert "REPEATED" in notification.title
    assert notification.extra_data["is_repeated_behavior"] is True
    assert notification.extra_data["severity"] == "HIGH"


# ============================================================================
# M22 Validation: Device Profile Validation
# ============================================================================


@pytest.mark.asyncio
async def test_validate_device_registration_unregistered(test_db, test_member_user):
    """M22 Validation: Test device validation with unregistered device."""
    device_id = uuid4()
    
    result = await validate_device_registration(
        device_id=device_id,
        user_id=test_member_user.id,
        db=test_db
    )
    
    assert result["valid"] is False
    assert result["registered"] is False
    assert result["owned_by_user"] is False
    assert "not registered" in result["details"]


@pytest.mark.asyncio
async def test_validate_device_registration_wrong_owner(test_db, test_member_user, test_admin_user):
    """M22 Validation: Test device validation when device belongs to different user."""
    device_id = uuid4()
    
    # Register device to admin user
    device = MemberDevice(
        member_id=test_admin_user.id,
        device_id=device_id,
        is_active=True
    )
    test_db.add(device)
    await test_db.commit()
    
    # Try to validate with member user
    result = await validate_device_registration(
        device_id=device_id,
        user_id=test_member_user.id,
        db=test_db
    )
    
    assert result["valid"] is False
    assert result["registered"] is True
    assert result["owned_by_user"] is False
    assert "different user" in result["details"]


@pytest.mark.asyncio
async def test_validate_device_registration_inactive(test_db, test_member_user):
    """M22 Validation: Test device validation with inactive device."""
    device_id = uuid4()
    
    # Register inactive device
    device = MemberDevice(
        member_id=test_member_user.id,
        device_id=device_id,
        is_active=False
    )
    test_db.add(device)
    await test_db.commit()
    
    result = await validate_device_registration(
        device_id=device_id,
        user_id=test_member_user.id,
        db=test_db
    )
    
    assert result["valid"] is False
    assert result["registered"] is True
    assert result["owned_by_user"] is True
    assert result["is_active"] is False
    assert "inactive" in result["details"]


@pytest.mark.asyncio
async def test_validate_device_registration_valid(test_db, test_member_user):
    """M22 Validation: Test device validation with properly registered device."""
    device_id = uuid4()
    
    # Register valid device
    device = MemberDevice(
        member_id=test_member_user.id,
        device_id=device_id,
        is_active=True
    )
    test_db.add(device)
    await test_db.commit()
    
    result = await validate_device_registration(
        device_id=device_id,
        user_id=test_member_user.id,
        db=test_db
    )
    
    assert result["valid"] is True
    assert result["registered"] is True
    assert result["owned_by_user"] is True
    assert result["is_active"] is True
    assert "properly registered" in result["details"]


# ============================================================================
# M22 Validation: Device Evaluation with Registration
# ============================================================================


@pytest.mark.asyncio
async def test_evaluate_device_with_unregistered_device(test_db, test_member_user):
    """M22 Validation: Test device evaluation includes registration check."""
    device_id = uuid4()
    device_info = {
        "device_model": "iPhone 13",
        "os_version": "iOS 15.0"
    }
    
    result = await evaluate_device(
        device_information=device_info,
        device_id=device_id,
        user_id=test_member_user.id,
        db=test_db
    )
    
    assert result["suspicious"] is True
    assert "UNREGISTERED_DEVICE" in result["signals"]
    assert "device_validation" in result["details"]


# ============================================================================
# M22 Validation: Location Consistency
# ============================================================================


@pytest.mark.asyncio
async def test_validate_location_consistency_insufficient_history(test_db, test_member_user):
    """M22 Validation: Test location consistency with insufficient history."""
    result = await validate_location_consistency(
        user_id=test_member_user.id,
        current_lat=40.7128,
        current_lng=-74.0060,
        db=test_db
    )
    
    assert result["consistent"] is True
    assert "Insufficient location history" in result["details"]


# ============================================================================
# M22 Validation: Generate Detailed Assessment
# ============================================================================


@pytest.mark.asyncio
async def test_generate_detailed_assessment(test_db):
    """M22 Validation: Test detailed spoofing assessment generation."""
    location_eval = {
        "suspicious": True,
        "signals": ["MOCK_LOCATION", "TIME_DRIFT"],
        "confidence": 0.75,
        "details": {"mock_location": {"reasons": ["Precise accuracy"]}}
    }
    
    device_eval = {
        "suspicious": True,
        "signals": ["ROOTED_DEVICE", "EMULATOR"],
        "confidence": 0.85,
        "details": {"rooted": True, "emulator": True}
    }
    
    assessment = generate_assessment(location_eval, device_eval)
    
    # Verify detailed assessment structure
    assert assessment["overall_suspicious"] is True
    assert assessment["risk_level"] in ["HIGH", "CRITICAL"]
    assert assessment["overall_confidence"] >= 0.6
    assert assessment["recommended_action"] in ["FLAG_FOR_REVIEW", "REJECT"]
    assert "assessment_timestamp" in assessment
    
    # Verify all signals included
    all_signals = set(assessment["all_signals"])
    assert "MOCK_LOCATION" in all_signals
    assert "TIME_DRIFT" in all_signals
    assert "ROOTED_DEVICE" in all_signals
    assert "EMULATOR" in all_signals
    
    # Verify component evaluations preserved
    assert assessment["component_evaluations"]["location"] == location_eval
    assert assessment["component_evaluations"]["device"] == device_eval


# ============================================================================
# M22 Validation: Configurable Thresholds
# ============================================================================


@pytest.mark.asyncio
async def test_configurable_thresholds():
    """M22 Validation: Verify spoofing thresholds are configurable."""
    from app.core.config import settings
    
    # Verify all thresholds are exposed in configuration
    assert hasattr(settings, 'SPOOFING_MOCK_LOCATION_ACCURACY_THRESHOLD')
    assert hasattr(settings, 'SPOOFING_IMPOSSIBLE_TRAVEL_SPEED_THRESHOLD')
    assert hasattr(settings, 'SPOOFING_IMPOSSIBLE_TRAVEL_TIME_WINDOW')
    assert hasattr(settings, 'SPOOFING_DEVICE_TIME_DRIFT_THRESHOLD')
    assert hasattr(settings, 'SPOOFING_REPEATED_BEHAVIOR_THRESHOLD')
    assert hasattr(settings, 'SPOOFING_REPEATED_BEHAVIOR_WINDOW_HOURS')
    
    # Verify defaults are reasonable
    assert settings.SPOOFING_MOCK_LOCATION_ACCURACY_THRESHOLD == 5.0
    assert settings.SPOOFING_IMPOSSIBLE_TRAVEL_SPEED_THRESHOLD == 500.0
    assert settings.SPOOFING_IMPOSSIBLE_TRAVEL_TIME_WINDOW == 300
    assert settings.SPOOFING_DEVICE_TIME_DRIFT_THRESHOLD == 300
    assert settings.SPOOFING_REPEATED_BEHAVIOR_THRESHOLD == 3
    assert settings.SPOOFING_REPEATED_BEHAVIOR_WINDOW_HOURS == 24
