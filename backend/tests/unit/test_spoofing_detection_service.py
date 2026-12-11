"""Tests for M22 Spoofing Detection Service."""

import pytest
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from app.services.spoofing_detection_service import (
    evaluate_location,
    detect_mock_location,
    detect_impossible_travel,
    evaluate_device,
    generate_assessment
)
from app.models.presence_event import PresenceEvent, PresenceEventType, PresenceStatus
from app.models.attendance import AttendanceRecord, AttendanceStatus


@pytest.mark.asyncio
async def test_detect_mock_location_suspicious():
    """Test mock location detection with suspicious signals."""
    # Suspiciously precise accuracy
    result = detect_mock_location(accuracy=2.0, provider="gps")
    
    assert result["suspicious"] is True
    assert len(result["reasons"]) > 0
    assert "precise accuracy" in result["reasons"][0].lower()
    assert result["confidence"] > 0.0


@pytest.mark.asyncio
async def test_detect_mock_location_invalid_provider():
    """Test mock location detection with invalid provider."""
    result = detect_mock_location(accuracy=15.0, provider="unknown")
    
    assert result["suspicious"] is True
    assert "provider" in result["reasons"][0].lower()
    assert result["confidence"] > 0.0


@pytest.mark.asyncio
async def test_detect_mock_location_normal():
    """Test mock location detection with normal signals."""
    result = detect_mock_location(accuracy=15.0, provider="gps")
    
    assert result["suspicious"] is False
    assert result["confidence"] == 0.0


@pytest.mark.asyncio
async def test_detect_impossible_travel_no_history(test_db, test_member_user):
    """Test impossible travel detection with no previous location."""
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
async def test_detect_impossible_travel_suspicious(test_db, test_member_user, test_session):
    """Test impossible travel detection with physically impossible speed."""
    # Create attendance record
    attendance = AttendanceRecord(
        session_id=test_session.id,
        member_id=test_member_user.id,
        check_in_time=datetime.now(timezone.utc),
        latitude=40.7128,  # New York
        longitude=-74.0060,
        gps_accuracy_meters=10.0,
        distance_meters=0.0,
        photo_path="/test/photo.jpg",
        final_status=AttendanceStatus.PRESENT
    )
    test_db.add(attendance)
    await test_db.flush()
    
    # Create previous presence event (New York)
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
    
    # Try to check in from London 2 minutes later (impossible)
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


@pytest.mark.asyncio
async def test_detect_impossible_travel_normal(test_db, test_member_user, test_session):
    """Test impossible travel detection with reasonable movement."""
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
    
    # Create previous presence event (same location)
    previous_time = datetime.now(timezone.utc) - timedelta(minutes=2)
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
    
    # Move slightly (100 meters) - reasonable walking speed
    result = await detect_impossible_travel(
        user_id=test_member_user.id,
        current_lat=40.7138,  # ~1km north
        current_lng=-74.0060,
        current_time=datetime.now(timezone.utc),
        db=test_db
    )
    
    assert result["suspicious"] is False
    assert result["speed_kmh"] < 500.0


@pytest.mark.asyncio
async def test_evaluate_device_rooted():
    """Test device evaluation with rooted device."""
    device_info = {
        "is_rooted": True,
        "device_model": "Test Device"
    }
    
    result = await evaluate_device(device_info)
    
    assert result["suspicious"] is True
    assert "ROOTED_DEVICE" in result["signals"]
    assert result["confidence"] > 0.0


@pytest.mark.asyncio
async def test_evaluate_device_emulator():
    """Test device evaluation with emulator."""
    device_info = {
        "is_emulator": True,
        "device_model": "Android SDK"
    }
    
    result = await evaluate_device(device_info)
    
    assert result["suspicious"] is True
    assert "EMULATOR" in result["signals"]
    assert result["confidence"] > 0.0


@pytest.mark.asyncio
async def test_evaluate_device_multiple_signals():
    """Test device evaluation with multiple suspicious signals."""
    device_info = {
        "is_rooted": True,
        "is_emulator": True,
        "developer_mode_enabled": True,
        "adb_enabled": True,
        "mock_location_app": "FakeGPS"
    }
    
    result = await evaluate_device(device_info)
    
    assert result["suspicious"] is True
    assert len(result["signals"]) == 5
    assert result["confidence"] > 0.5


@pytest.mark.asyncio
async def test_evaluate_device_normal():
    """Test device evaluation with normal device."""
    device_info = {
        "device_model": "iPhone 13",
        "os_version": "iOS 15.0"
    }
    
    result = await evaluate_device(device_info)
    
    assert result["suspicious"] is False
    assert len(result["signals"]) == 0
    assert result["confidence"] == 0.0


@pytest.mark.asyncio
async def test_evaluate_device_no_info():
    """Test device evaluation with no device information."""
    result = await evaluate_device(None)
    
    assert result["suspicious"] is False
    assert result["confidence"] == 0.0


@pytest.mark.asyncio
async def test_evaluate_location_normal(test_db):
    """Test location evaluation with normal signals."""
    result = await evaluate_location(
        latitude=40.7128,
        longitude=-74.0060,
        accuracy=15.0,
        provider="gps",
        captured_at=datetime.now(timezone.utc),
        db=test_db
    )
    
    assert result["suspicious"] is False
    assert len(result["signals"]) == 0
    assert result["confidence"] == 0.0


@pytest.mark.asyncio
async def test_evaluate_location_suspicious(test_db):
    """Test location evaluation with suspicious signals."""
    result = await evaluate_location(
        latitude=40.7128,
        longitude=-74.0060,
        accuracy=2.0,  # Suspiciously precise
        provider="unknown",  # Invalid provider
        captured_at=datetime.now(timezone.utc) - timedelta(hours=1),  # Time drift
        db=test_db
    )
    
    assert result["suspicious"] is True
    assert len(result["signals"]) >= 2
    assert result["confidence"] > 0.0


@pytest.mark.asyncio
async def test_generate_assessment_low_risk():
    """Test assessment generation with low risk."""
    location_eval = {
        "suspicious": False,
        "signals": [],
        "confidence": 0.0,
        "details": {}
    }
    
    device_eval = {
        "suspicious": False,
        "signals": [],
        "confidence": 0.0,
        "details": {}
    }
    
    assessment = generate_assessment(location_eval, device_eval)
    
    assert assessment["overall_suspicious"] is False
    assert assessment["risk_level"] == "LOW"
    assert assessment["recommended_action"] == "ACCEPT"
    assert assessment["overall_confidence"] == 0.0


@pytest.mark.asyncio
async def test_generate_assessment_high_risk():
    """Test assessment generation with high risk."""
    location_eval = {
        "suspicious": True,
        "signals": ["MOCK_LOCATION", "IMPOSSIBLE_TRAVEL"],
        "confidence": 0.8,
        "details": {}
    }
    
    device_eval = {
        "suspicious": True,
        "signals": ["EMULATOR", "ROOTED_DEVICE"],
        "confidence": 0.7,
        "details": {}
    }
    
    assessment = generate_assessment(location_eval, device_eval)
    
    assert assessment["overall_suspicious"] is True
    assert assessment["risk_level"] in ["HIGH", "CRITICAL"]
    assert assessment["recommended_action"] in ["FLAG_FOR_REVIEW", "REJECT"]
    assert assessment["overall_confidence"] >= 0.6


@pytest.mark.asyncio
async def test_generate_assessment_medium_risk():
    """Test assessment generation with medium risk."""
    location_eval = {
        "suspicious": True,
        "signals": ["MOCK_LOCATION"],
        "confidence": 0.5,
        "details": {}
    }
    
    assessment = generate_assessment(location_eval)
    
    assert assessment["overall_suspicious"] is True
    assert assessment["risk_level"] in ["LOW", "MEDIUM"]
    assert assessment["overall_confidence"] > 0.0
