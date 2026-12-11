"""Spoofing Detection Service - Evaluates location and device signals for suspicious behavior."""

from typing import Dict, Any, Optional, List
from datetime import datetime, timezone, timedelta
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func as sql_func

from app.models.presence_event import PresenceEvent
from app.models.attendance import AttendanceRecord
from app.models.spoofing_event import SpoofingEvent
from app.models.member_device import MemberDevice
from app.models.activity_history import ActivityHistory, HistoryCategory, ActivityType
from app.core.config import settings


async def evaluate_location(
    latitude: float,
    longitude: float,
    accuracy: float,
    provider: Optional[str],
    captured_at: Optional[datetime],
    db: AsyncSession,
    user_id: Optional[UUID] = None
) -> Dict[str, Any]:
    """
    Evaluate location data for suspicious signals.
    
    Performs multiple checks:
    - Mock location detection
    - Accuracy analysis
    - Provider validation
    - Time drift detection
    
    Args:
        latitude: GPS latitude
        longitude: GPS longitude
        accuracy: GPS accuracy in meters
        provider: Location provider ("gps", "network", etc.)
        captured_at: Client-reported capture timestamp
        db: Database session
        user_id: User ID for impossible travel check
        
    Returns:
        Dict containing:
        - suspicious: bool
        - signals: list of detected suspicious signals
        - confidence: float (0.0-1.0)
        - details: dict with specific findings
    """
    signals = []
    details = {}
    
    # Check for mock location indicators
    mock_result = detect_mock_location(accuracy, provider)
    if mock_result["suspicious"]:
        signals.append("MOCK_LOCATION")
        details["mock_location"] = mock_result
    
    # Check for time drift
    if captured_at:
        time_drift = detect_time_drift(captured_at)
        if time_drift["suspicious"]:
            signals.append("TIME_DRIFT")
            details["time_drift"] = time_drift
    
    # Check for impossible travel if user_id provided
    if user_id:
        travel_result = await detect_impossible_travel(
            user_id=user_id,
            current_lat=latitude,
            current_lng=longitude,
            current_time=datetime.now(timezone.utc),
            db=db
        )
        if travel_result["suspicious"]:
            signals.append("IMPOSSIBLE_TRAVEL")
            details["impossible_travel"] = travel_result
    
    # Calculate overall confidence
    confidence = calculate_confidence(signals)
    
    return {
        "suspicious": len(signals) > 0,
        "signals": signals,
        "confidence": confidence,
        "details": details
    }


def detect_mock_location(
    accuracy: float,
    provider: Optional[str]
) -> Dict[str, Any]:
    """
    Detect mock/fake GPS locations.
    
    Indicators:
    - Suspiciously precise accuracy (< threshold meters consistently)
    - Invalid or missing provider
    - Exact same accuracy across multiple readings
    
    Args:
        accuracy: GPS accuracy in meters
        provider: Location provider string
        
    Returns:
        Dict containing:
        - suspicious: bool
        - reason: str explaining detection
        - confidence: float
    """
    suspicious = False
    reasons = []
    
    # Use configurable threshold
    threshold = settings.SPOOFING_MOCK_LOCATION_ACCURACY_THRESHOLD
    
    # Check for suspiciously precise accuracy
    if accuracy < threshold:
        suspicious = True
        reasons.append(f"Unrealistically precise accuracy: {accuracy}m (threshold: {threshold}m)")
    
    # Check for missing or invalid provider
    if not provider or provider not in ["gps", "network", "fused"]:
        suspicious = True
        reasons.append(f"Invalid location provider: {provider}")
    
    # Confidence based on number of indicators
    confidence = min(len(reasons) * 0.4, 0.9) if suspicious else 0.0
    
    return {
        "suspicious": suspicious,
        "reasons": reasons,
        "confidence": confidence
    }


async def detect_impossible_travel(
    user_id: UUID,
    current_lat: float,
    current_lng: float,
    current_time: datetime,
    db: AsyncSession
) -> Dict[str, Any]:
    """
    Detect physically impossible travel between consecutive location readings.
    
    Calculates speed between last known location and current location.
    Flags if speed exceeds physically reasonable threshold.
    
    Args:
        user_id: User ID to check history for
        current_lat: Current latitude
        current_lng: Current longitude
        current_time: Current timestamp
        db: Database session
        
    Returns:
        Dict containing:
        - suspicious: bool
        - speed_kmh: float (calculated speed)
        - time_diff_seconds: float
        - distance_km: float
        - confidence: float
    """
    # Use configurable thresholds
    speed_threshold = settings.SPOOFING_IMPOSSIBLE_TRAVEL_SPEED_THRESHOLD
    time_window = settings.SPOOFING_IMPOSSIBLE_TRAVEL_TIME_WINDOW
    
    # Get most recent location for this user through attendance records
    result = await db.execute(
        select(PresenceEvent)
        .join(AttendanceRecord, PresenceEvent.attendance_id == AttendanceRecord.id)
        .where(AttendanceRecord.member_id == user_id)
        .order_by(PresenceEvent.created_at.desc())
        .limit(1)
    )
    last_event = result.scalar_one_or_none()
    
    if not last_event:
        # No previous location to compare
        return {
            "suspicious": False,
            "reason": "No previous location data",
            "confidence": 0.0
        }
    
    # Calculate time difference
    time_diff = (current_time - last_event.created_at).total_seconds()
    
    # Only check if recent (within time window)
    if time_diff > time_window:
        return {
            "suspicious": False,
            "reason": f"Time difference too large: {time_diff}s",
            "confidence": 0.0
        }
    
    # Calculate distance using Haversine formula
    distance_km = calculate_haversine_distance(
        last_event.latitude,
        last_event.longitude,
        current_lat,
        current_lng
    )
    
    # Calculate speed in km/h
    if time_diff > 0:
        speed_kmh = (distance_km / time_diff) * 3600
    else:
        speed_kmh = 0.0
    
    # Check if speed exceeds threshold
    suspicious = speed_kmh > speed_threshold
    
    # Higher confidence for more extreme speeds
    if suspicious:
        confidence = min(0.5 + (speed_kmh / speed_threshold) * 0.4, 0.95)
    else:
        confidence = 0.0
    
    return {
        "suspicious": suspicious,
        "speed_kmh": round(speed_kmh, 2),
        "time_diff_seconds": round(time_diff, 2),
        "distance_km": round(distance_km, 3),
        "confidence": confidence,
        "threshold_kmh": speed_threshold
    }


async def evaluate_device(
    device_information: Optional[Dict[str, Any]],
    device_id: Optional[UUID] = None,
    user_id: Optional[UUID] = None,
    db: Optional[AsyncSession] = None
) -> Dict[str, Any]:
    """
    Evaluate device information for suspicious signals.
    
    Checks:
    - Rooted/jailbroken indicators
    - Emulator detection
    - Developer mode enabled
    - Debugging enabled
    - Device registration validation (M22 Validation)
    
    Args:
        device_information: Dict containing device metadata
        device_id: Device UUID for registration validation
        user_id: User ID for device ownership validation
        db: Database session for device validation
        
    Returns:
        Dict containing:
        - suspicious: bool
        - signals: list of detected signals
        - confidence: float
        - details: dict with findings
    """
    if not device_information:
        return {
            "suspicious": False,
            "signals": [],
            "confidence": 0.0,
            "details": {"reason": "No device information provided"}
        }
    
    signals = []
    details = {}
    
    # Check for rooted/jailbroken device
    if device_information.get("is_rooted") or device_information.get("is_jailbroken"):
        signals.append("ROOTED_DEVICE")
        details["rooted"] = True
    
    # Check for emulator
    if device_information.get("is_emulator"):
        signals.append("EMULATOR")
        details["emulator"] = True
    
    # Check for developer mode
    if device_information.get("developer_mode_enabled"):
        signals.append("DEVELOPER_MODE")
        details["developer_mode"] = True
    
    # Check for debugging enabled
    if device_information.get("adb_enabled") or device_information.get("usb_debugging"):
        signals.append("DEBUGGING_ENABLED")
        details["debugging"] = True
    
    # Check for mock location app
    if device_information.get("mock_location_app"):
        signals.append("MOCK_LOCATION_APP")
        details["mock_app"] = device_information.get("mock_location_app")
    
    # M22 Validation: Validate device registration if device_id and user_id provided
    if device_id and user_id and db:
        device_validation = await validate_device_registration(device_id, user_id, db)
        if not device_validation["valid"]:
            signals.append("UNREGISTERED_DEVICE")
            details["device_validation"] = device_validation
    
    # Calculate confidence
    confidence = calculate_confidence(signals)
    
    return {
        "suspicious": len(signals) > 0,
        "signals": signals,
        "confidence": confidence,
        "details": details
    }


def generate_assessment(
    location_evaluation: Dict[str, Any],
    device_evaluation: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generate comprehensive spoofing assessment from individual evaluations.
    
    Combines location and device evaluations into a single assessment
    with overall risk score and recommended actions.
    
    M22 Validation: Produces detailed assessment with signals, confidence/risk,
    and recommended action.
    
    Args:
        location_evaluation: Result from evaluate_location()
        device_evaluation: Result from evaluate_device() (optional)
        
    Returns:
        Dict containing:
        - overall_suspicious: bool
        - risk_level: str ("LOW", "MEDIUM", "HIGH", "CRITICAL")
        - all_signals: list of all detected signals
        - overall_confidence: float
        - recommended_action: str
        - component_evaluations: dict with individual results
        - assessment_timestamp: ISO timestamp
    """
    all_signals = location_evaluation.get("signals", [])
    confidences = [location_evaluation.get("confidence", 0.0)]
    
    if device_evaluation:
        all_signals.extend(device_evaluation.get("signals", []))
        confidences.append(device_evaluation.get("confidence", 0.0))
    
    # Calculate overall confidence (weighted average)
    overall_confidence = sum(confidences) / len(confidences) if confidences else 0.0
    
    # Determine risk level
    if overall_confidence >= 0.8:
        risk_level = "CRITICAL"
        recommended_action = "REJECT"
    elif overall_confidence >= 0.6:
        risk_level = "HIGH"
        recommended_action = "FLAG_FOR_REVIEW"
    elif overall_confidence >= 0.4:
        risk_level = "MEDIUM"
        recommended_action = "WARN"
    else:
        risk_level = "LOW"
        recommended_action = "ACCEPT"
    
    return {
        "overall_suspicious": len(all_signals) > 0,
        "risk_level": risk_level,
        "all_signals": list(set(all_signals)),  # Remove duplicates
        "overall_confidence": round(overall_confidence, 3),
        "recommended_action": recommended_action,
        "component_evaluations": {
            "location": location_evaluation,
            "device": device_evaluation
        },
        "assessment_timestamp": datetime.now(timezone.utc).isoformat()
    }


# M22 Security Functions


async def record_spoofing_event(
    user_id: UUID,
    detection_type: str,
    confidence: float,
    description: str,
    device_information: Optional[Dict[str, Any]],
    location_snapshot: Optional[Dict[str, Any]],
    attendance_id: Optional[UUID],
    event_id: Optional[UUID],
    db: AsyncSession
) -> SpoofingEvent:
    """
    Record a suspicious spoofing detection event.
    
    M22 Security: Records suspicious detection results as immutable security events.
    
    Args:
        user_id: User associated with the event
        detection_type: Type of detection (MOCK_LOCATION, IMPOSSIBLE_TRAVEL, etc.)
        confidence: Detection confidence (0.0-1.0)
        description: Human-readable description
        device_information: Device metadata snapshot
        location_snapshot: Location data snapshot
        attendance_id: Related attendance record (optional)
        event_id: Related session (optional)
        db: Database session
        
    Returns:
        Created SpoofingEvent
    """
    spoofing_event = SpoofingEvent(
        user_id=user_id,
        detection_type=detection_type,
        confidence=confidence,
        description=description,
        device_information=device_information,
        location_snapshot=location_snapshot,
        attendance_id=attendance_id,
        event_id=event_id
    )
    
    db.add(spoofing_event)
    await db.flush()
    
    return spoofing_event


async def calculate_repeated_suspicious_behavior(
    user_id: UUID,
    db: AsyncSession
) -> Dict[str, Any]:
    """
    Calculate repeated suspicious behavior for a user.
    
    M22 Security: Detects patterns of repeated suspicious behavior within
    configured time windows.
    
    Args:
        user_id: User to check
        db: Database session
        
    Returns:
        Dict containing:
        - is_repeated: bool
        - event_count: int
        - time_window_hours: int
        - events: list of recent events
        - threshold: int (configured threshold)
    """
    # Use configurable thresholds
    threshold = settings.SPOOFING_REPEATED_BEHAVIOR_THRESHOLD
    window_hours = settings.SPOOFING_REPEATED_BEHAVIOR_WINDOW_HOURS
    
    # Calculate time window start
    window_start = datetime.now(timezone.utc) - timedelta(hours=window_hours)
    
    # Query recent spoofing events
    result = await db.execute(
        select(SpoofingEvent)
        .where(
            SpoofingEvent.user_id == user_id,
            SpoofingEvent.created_at >= window_start
        )
        .order_by(SpoofingEvent.created_at.desc())
    )
    events = result.scalars().all()
    
    event_count = len(events)
    is_repeated = event_count >= threshold
    
    # Format events for response
    event_list = [
        {
            "id": str(event.id),
            "detection_type": event.detection_type,
            "confidence": float(event.confidence) if event.confidence else 0.0,
            "created_at": event.created_at.isoformat()
        }
        for event in events
    ]
    
    return {
        "is_repeated": is_repeated,
        "event_count": event_count,
        "time_window_hours": window_hours,
        "events": event_list,
        "threshold": threshold
    }


async def notify_administrators_of_spoofing(
    user_id: UUID,
    detection_type: str,
    confidence: float,
    is_repeated_behavior: bool,
    db: AsyncSession
) -> List[UUID]:
    """
    Notify administrators of suspicious spoofing detection.
    
    M22 Security: Creates notification records for administrators using the
    existing activity_history notification infrastructure.
    
    Args:
        user_id: User with suspicious activity
        detection_type: Type of detection
        confidence: Detection confidence
        is_repeated_behavior: Whether this is repeated behavior
        db: Database session
        
    Returns:
        List of administrator IDs who were notified
    """
    from app.models.user import User, UserRole
    
    # Get all administrators
    result = await db.execute(
        select(User).where(User.role == UserRole.ADMIN)
    )
    administrators = result.scalars().all()
    
    # Create notification for each administrator
    notified_admins = []
    for admin in administrators:
        # Determine severity based on confidence and repetition
        if is_repeated_behavior:
            title = f"⚠️ REPEATED Suspicious Activity Detected"
            severity = "HIGH"
        elif confidence >= 0.8:
            title = f"🚨 CRITICAL Spoofing Attempt Detected"
            severity = "CRITICAL"
        elif confidence >= 0.6:
            title = f"⚠️ HIGH Risk Spoofing Detected"
            severity = "HIGH"
        else:
            title = f"⚠️ Suspicious Activity Detected"
            severity = "MEDIUM"
        
        # Create detailed description
        description = (
            f"Suspicious {detection_type} detected for user {user_id}. "
            f"Confidence: {confidence:.1%}. "
            f"{'This is repeated suspicious behavior. ' if is_repeated_behavior else ''}"
            f"Severity: {severity}. Review required."
        )
        
        # Create notification using activity_history
        notification = ActivityHistory(
            user_id=admin.id,
            category=HistoryCategory.NOTIFICATION,
            activity_type=ActivityType.NOTIFICATION_SENT,
            title=title,
            description=description,
            extra_data={
                "subject_user_id": str(user_id),
                "detection_type": detection_type,
                "confidence": confidence,
                "is_repeated_behavior": is_repeated_behavior,
                "severity": severity,
                "notification_type": "SPOOFING_DETECTION"
            }
        )
        
        db.add(notification)
        notified_admins.append(admin.id)
    
    await db.flush()
    
    return notified_admins


# M22 Validation Functions


async def validate_device_registration(
    device_id: UUID,
    user_id: UUID,
    db: AsyncSession
) -> Dict[str, Any]:
    """
    Validate device registration against member_devices table.
    
    M22 Validation: Validates device profile against registered devices.
    
    Args:
        device_id: Device UUID
        user_id: User UUID
        db: Database session
        
    Returns:
        Dict containing:
        - valid: bool
        - registered: bool
        - owned_by_user: bool
        - is_active: bool (if registered)
        - details: str
    """
    # Query for device registration
    result = await db.execute(
        select(MemberDevice).where(
            MemberDevice.device_id == device_id
        )
    )
    device = result.scalar_one_or_none()
    
    if not device:
        return {
            "valid": False,
            "registered": False,
            "owned_by_user": False,
            "details": f"Device {device_id} is not registered"
        }
    
    # Check if device belongs to the requesting user
    if device.member_id != user_id:
        return {
            "valid": False,
            "registered": True,
            "owned_by_user": False,
            "is_active": device.is_active,
            "actual_owner": str(device.member_id),
            "details": f"Device {device_id} is registered to a different user"
        }
    
    # Check if device is active
    if not device.is_active:
        return {
            "valid": False,
            "registered": True,
            "owned_by_user": True,
            "is_active": False,
            "details": f"Device {device_id} is registered but inactive"
        }
    
    # Device is valid
    return {
        "valid": True,
        "registered": True,
        "owned_by_user": True,
        "is_active": True,
        "details": "Device is properly registered and active"
    }


async def validate_location_consistency(
    user_id: UUID,
    current_lat: float,
    current_lng: float,
    db: AsyncSession,
    max_history: int = 10
) -> Dict[str, Any]:
    """
    Validate location consistency against recent location history.
    
    M22 Validation: Checks for location jumping, teleportation patterns,
    and other inconsistencies in location reporting.
    
    Args:
        user_id: User to check
        current_lat: Current latitude
        current_lng: Current longitude
        db: Database session
        max_history: Number of recent locations to analyze
        
    Returns:
        Dict containing:
        - consistent: bool
        - patterns: list of detected patterns
        - average_movement_speed: float (km/h)
        - suspicious_jumps: int
        - details: dict
    """
    # Get recent location history
    result = await db.execute(
        select(PresenceEvent)
        .join(AttendanceRecord, PresenceEvent.attendance_id == AttendanceRecord.id)
        .where(AttendanceRecord.member_id == user_id)
        .order_by(PresenceEvent.created_at.desc())
        .limit(max_history)
    )
    events = result.scalars().all()
    
    if len(events) < 2:
        return {
            "consistent": True,
            "patterns": [],
            "details": "Insufficient location history for consistency analysis"
        }
    
    # Analyze movement patterns
    patterns = []
    suspicious_jumps = 0
    speeds = []
    
    for i in range(len(events) - 1):
        current_event = events[i]
        previous_event = events[i + 1]
        
        # Calculate distance and time
        distance_km = calculate_haversine_distance(
            previous_event.latitude,
            previous_event.longitude,
            current_event.latitude,
            current_event.longitude
        )
        
        # Handle timezone-aware/naive datetimes
        current_time = current_event.created_at
        previous_time = previous_event.created_at
        if current_time.tzinfo is None:
            current_time = current_time.replace(tzinfo=timezone.utc)
        if previous_time.tzinfo is None:
            previous_time = previous_time.replace(tzinfo=timezone.utc)
        time_diff = (current_time - previous_time).total_seconds()
        
        if time_diff > 0:
            speed_kmh = (distance_km / time_diff) * 3600
            speeds.append(speed_kmh)
            
            # Check for suspicious jumps
            if speed_kmh > settings.SPOOFING_IMPOSSIBLE_TRAVEL_SPEED_THRESHOLD:
                suspicious_jumps += 1
                patterns.append(f"Impossible travel detected: {speed_kmh:.1f} km/h")
    
    # Calculate average speed
    avg_speed = sum(speeds) / len(speeds) if speeds else 0.0
    
    # Determine consistency
    consistent = suspicious_jumps == 0
    
    return {
        "consistent": consistent,
        "patterns": patterns,
        "average_movement_speed": round(avg_speed, 2),
        "suspicious_jumps": suspicious_jumps,
        "location_history_size": len(events),
        "details": {
            "speeds": [round(s, 2) for s in speeds],
            "threshold_kmh": settings.SPOOFING_IMPOSSIBLE_TRAVEL_SPEED_THRESHOLD
        }
    }


# Helper functions


def detect_time_drift(captured_at: datetime) -> Dict[str, Any]:
    """Detect suspicious time drift between client and server."""
    server_time = datetime.now(timezone.utc)
    
    # Handle timezone-naive datetimes (treat as UTC)
    if captured_at.tzinfo is None:
        captured_at = captured_at.replace(tzinfo=timezone.utc)
    
    drift_seconds = abs((server_time - captured_at).total_seconds())
    
    # Use configurable threshold
    threshold = settings.SPOOFING_DEVICE_TIME_DRIFT_THRESHOLD
    suspicious = drift_seconds > threshold
    
    return {
        "suspicious": suspicious,
        "drift_seconds": round(drift_seconds, 2),
        "threshold_seconds": threshold,
        "confidence": min(drift_seconds / 1000, 0.8) if suspicious else 0.0
    }


def calculate_haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate distance between two GPS coordinates using Haversine formula.
    
    Returns distance in kilometers.
    """
    from math import radians, sin, cos, sqrt, atan2
    
    # Earth radius in kilometers
    R = 6371.0
    
    # Convert to radians
    lat1_rad = radians(lat1)
    lon1_rad = radians(lon1)
    lat2_rad = radians(lat2)
    lon2_rad = radians(lon2)
    
    # Haversine formula
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = sin(dlat / 2)**2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlon / 2)**2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    
    distance = R * c
    return distance


def calculate_confidence(signals: list) -> float:
    """Calculate confidence score based on number and type of signals."""
    if not signals:
        return 0.0
    
    # Base confidence increases with more signals
    base_confidence = min(len(signals) * 0.3, 0.7)
    
    # Critical signals increase confidence more
    critical_signals = {"IMPOSSIBLE_TRAVEL", "MOCK_LOCATION", "EMULATOR", "UNREGISTERED_DEVICE"}
    critical_count = sum(1 for s in signals if s in critical_signals)
    
    confidence = base_confidence + (critical_count * 0.15)
    
    return min(confidence, 0.95)

