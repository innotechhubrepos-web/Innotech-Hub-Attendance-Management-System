"""Comprehensive unit tests for app/services/duration_service.py"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.duration_service import (
    calculate_outside_duration,
    calculate_attendance_duration
)
from app.models.presence_event import PresenceEvent, PresenceStatus


# ============================================================================
# TEST FIXTURES
# ============================================================================

@pytest.fixture
def attendance_id():
    """Generate a test attendance ID."""
    return uuid4()


@pytest.fixture
def mock_db_session():
    """Create a mock AsyncSession."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def base_datetime():
    """Create a base datetime with timezone."""
    return datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)


# ============================================================================
# calculate_outside_duration Tests
# ============================================================================

@pytest.mark.asyncio
async def test_calculate_outside_duration_no_events(mock_db_session, attendance_id):
    """Test: Returns 0 when no presence events exist."""
    # Mock empty result
    mock_result = MagicMock()
    mock_result.scalars().all.return_value = []
    mock_db_session.execute.return_value = mock_result

    result = await calculate_outside_duration(attendance_id, mock_db_session)

    assert result == 0
    mock_db_session.execute.assert_called_once()


@pytest.mark.asyncio
async def test_calculate_outside_duration_no_transitions(mock_db_session, attendance_id, base_datetime):
    """Test: Returns 0 when all events are ACTIVE (no outside periods)."""
    # Create events that are all ACTIVE
    events = [
        MagicMock(
            status=PresenceStatus.ACTIVE,
            recorded_at=base_datetime + timedelta(minutes=i)
        )
        for i in range(5)
    ]

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = events
    mock_db_session.execute.return_value = mock_result

    result = await calculate_outside_duration(attendance_id, mock_db_session)

    assert result == 0


@pytest.mark.asyncio
async def test_calculate_outside_duration_single_outside_period(mock_db_session, attendance_id, base_datetime):
    """Test: Calculates single outside period correctly."""
    # ACTIVE -> OUTSIDE (1 min) -> ACTIVE
    events = [
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime),
        MagicMock(status=PresenceStatus.OUTSIDE, recorded_at=base_datetime + timedelta(minutes=1)),
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime + timedelta(minutes=3)),
    ]

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = events
    mock_db_session.execute.return_value = mock_result

    result = await calculate_outside_duration(attendance_id, mock_db_session)

    # Outside for 2 minutes (from minute 1 to minute 3)
    assert result == 2


@pytest.mark.asyncio
async def test_calculate_outside_duration_multiple_outside_periods(mock_db_session, attendance_id, base_datetime):
    """Test: Correctly sums multiple outside periods."""
    # ACTIVE -> OUTSIDE (2 min) -> ACTIVE -> OUTSIDE (3 min) -> ACTIVE
    events = [
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime),
        MagicMock(status=PresenceStatus.OUTSIDE, recorded_at=base_datetime + timedelta(minutes=1)),
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime + timedelta(minutes=3)),
        MagicMock(status=PresenceStatus.OUTSIDE, recorded_at=base_datetime + timedelta(minutes=5)),
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime + timedelta(minutes=8)),
    ]

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = events
    mock_db_session.execute.return_value = mock_result

    result = await calculate_outside_duration(attendance_id, mock_db_session)

    # First period: 2 minutes (1 to 3)
    # Second period: 3 minutes (5 to 8)
    # Total: 5 minutes
    assert result == 5


@pytest.mark.asyncio
async def test_calculate_outside_duration_left_status(mock_db_session, attendance_id, base_datetime):
    """Test: Treats LEFT status same as OUTSIDE."""
    # ACTIVE -> LEFT (2 min) -> ACTIVE
    events = [
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime),
        MagicMock(status=PresenceStatus.LEFT, recorded_at=base_datetime + timedelta(minutes=1)),
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime + timedelta(minutes=3)),
    ]

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = events
    mock_db_session.execute.return_value = mock_result

    result = await calculate_outside_duration(attendance_id, mock_db_session)

    assert result == 2


@pytest.mark.asyncio
async def test_calculate_outside_duration_still_outside_at_end(mock_db_session, attendance_id, base_datetime):
    """Test: Calculates time from last OUTSIDE event to now if still outside."""
    current_time = datetime.now(timezone.utc)
    
    # ACTIVE -> OUTSIDE (last event)
    events = [
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime),
        MagicMock(status=PresenceStatus.OUTSIDE, recorded_at=base_datetime + timedelta(minutes=5)),
    ]

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = events
    mock_db_session.execute.return_value = mock_result

    result = await calculate_outside_duration(attendance_id, mock_db_session)

    # Should calculate from minute 5 to now
    # Exact value depends on timing, but should be >= 5 minutes
    assert result >= 5


@pytest.mark.asyncio
async def test_calculate_outside_duration_rounding(mock_db_session, attendance_id, base_datetime):
    """Test: Rounds seconds to nearest minute."""
    # Create 90 seconds outside (should round to 2 minutes)
    events = [
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime),
        MagicMock(status=PresenceStatus.OUTSIDE, recorded_at=base_datetime + timedelta(seconds=5)),
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime + timedelta(seconds=95)),
    ]

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = events
    mock_db_session.execute.return_value = mock_result

    result = await calculate_outside_duration(attendance_id, mock_db_session)

    # 90 seconds = 1.5 minutes, should round to 2
    assert result == 2


@pytest.mark.asyncio
async def test_calculate_outside_duration_mixed_outside_and_left(mock_db_session, attendance_id, base_datetime):
    """Test: Handles mix of OUTSIDE and LEFT statuses."""
    # ACTIVE -> OUTSIDE (1 min) -> ACTIVE -> LEFT (2 min) -> ACTIVE
    events = [
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime),
        MagicMock(status=PresenceStatus.OUTSIDE, recorded_at=base_datetime + timedelta(minutes=1)),
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime + timedelta(minutes=2)),
        MagicMock(status=PresenceStatus.LEFT, recorded_at=base_datetime + timedelta(minutes=3)),
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime + timedelta(minutes=5)),
    ]

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = events
    mock_db_session.execute.return_value = mock_result

    result = await calculate_outside_duration(attendance_id, mock_db_session)

    # First period: 1 minute (1 to 2)
    # Second period: 2 minutes (3 to 5)
    # Total: 3 minutes
    assert result == 3


@pytest.mark.asyncio
async def test_calculate_outside_duration_consecutive_outside_events(mock_db_session, attendance_id, base_datetime):
    """Test: Consecutive OUTSIDE events don't reset the outside period."""
    # ACTIVE -> OUTSIDE -> OUTSIDE -> ACTIVE
    events = [
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime),
        MagicMock(status=PresenceStatus.OUTSIDE, recorded_at=base_datetime + timedelta(minutes=1)),
        MagicMock(status=PresenceStatus.OUTSIDE, recorded_at=base_datetime + timedelta(minutes=2)),
        MagicMock(status=PresenceStatus.ACTIVE, recorded_at=base_datetime + timedelta(minutes=5)),
    ]

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = events
    mock_db_session.execute.return_value = mock_result

    result = await calculate_outside_duration(attendance_id, mock_db_session)

    # Should still count as continuous outside period from minute 1 to 5
    assert result == 4


# ============================================================================
# calculate_attendance_duration Tests
# ============================================================================

def test_calculate_attendance_duration_success():
    """Test: Calculates total and inside duration correctly."""
    check_in = datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)
    check_out = datetime(2024, 1, 15, 11, 0, 0, tzinfo=timezone.utc)
    outside_minutes = 15

    total_minutes, inside_minutes = calculate_attendance_duration(
        check_in, check_out, outside_minutes
    )

    assert total_minutes == 60
    assert inside_minutes == 45


def test_calculate_attendance_duration_zero_outside():
    """Test: All time inside when outside_minutes is 0."""
    check_in = datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)
    check_out = datetime(2024, 1, 15, 11, 0, 0, tzinfo=timezone.utc)
    outside_minutes = 0

    total_minutes, inside_minutes = calculate_attendance_duration(
        check_in, check_out, outside_minutes
    )

    assert total_minutes == 60
    assert inside_minutes == 60


def test_calculate_attendance_duration_all_outside():
    """Test: Inside duration is 0 when outside >= total."""
    check_in = datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)
    check_out = datetime(2024, 1, 15, 11, 0, 0, tzinfo=timezone.utc)
    outside_minutes = 60

    total_minutes, inside_minutes = calculate_attendance_duration(
        check_in, check_out, outside_minutes
    )

    assert total_minutes == 60
    assert inside_minutes == 0


def test_calculate_attendance_duration_outside_exceeds_total():
    """Test: Inside duration is 0 when outside > total (edge case)."""
    check_in = datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)
    check_out = datetime(2024, 1, 15, 11, 0, 0, tzinfo=timezone.utc)
    outside_minutes = 80  # More than total 60 minutes

    total_minutes, inside_minutes = calculate_attendance_duration(
        check_in, check_out, outside_minutes
    )

    assert total_minutes == 60
    assert inside_minutes == 0  # Should not go negative


def test_calculate_attendance_duration_short_session():
    """Test: Calculates correctly for short sessions."""
    check_in = datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)
    check_out = datetime(2024, 1, 15, 10, 5, 0, tzinfo=timezone.utc)
    outside_minutes = 1

    total_minutes, inside_minutes = calculate_attendance_duration(
        check_in, check_out, outside_minutes
    )

    assert total_minutes == 5
    assert inside_minutes == 4


def test_calculate_attendance_duration_fractional_seconds_rounding():
    """Test: Handles fractional seconds correctly (rounding to nearest minute)."""
    check_in = datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)
    # 1 hour 45 seconds = 60.75 minutes (rounds to 61)
    check_out = datetime(2024, 1, 15, 11, 0, 45, tzinfo=timezone.utc)
    outside_minutes = 15

    total_minutes, inside_minutes = calculate_attendance_duration(
        check_in, check_out, outside_minutes
    )

    # 60.75 minutes rounds to 61
    assert total_minutes == 61
    assert inside_minutes == 46


def test_calculate_attendance_duration_exact_rounding_down():
    """Test: Rounding down when fractional seconds < 30."""
    check_in = datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)
    # 1 hour 20 seconds = 60.33 minutes
    check_out = datetime(2024, 1, 15, 11, 0, 20, tzinfo=timezone.utc)
    outside_minutes = 10

    total_minutes, inside_minutes = calculate_attendance_duration(
        check_in, check_out, outside_minutes
    )

    # 60.33 minutes rounds to 60
    assert total_minutes == 60
    assert inside_minutes == 50


def test_calculate_attendance_duration_various_outside_values():
    """Test: Correctly handles various outside_minutes values."""
    check_in = datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)
    check_out = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)  # 120 minutes

    test_cases = [
        (0, 120),      # No outside
        (30, 90),      # 30 minutes outside
        (60, 60),      # Half outside
        (120, 0),      # All outside
        (1, 119),      # 1 minute outside
        (119, 1),      # 119 minutes outside
    ]

    for outside_minutes, expected_inside in test_cases:
        total_minutes, inside_minutes = calculate_attendance_duration(
            check_in, check_out, outside_minutes
        )

        assert total_minutes == 120, f"Total should be 120 for {outside_minutes} outside"
        assert inside_minutes == expected_inside, \
            f"Inside should be {expected_inside} for {outside_minutes} outside, got {inside_minutes}"


def test_calculate_attendance_duration_microseconds_precision():
    """Test: Handles microsecond precision correctly."""
    check_in = datetime(2024, 1, 15, 10, 0, 0, 0, tzinfo=timezone.utc)
    check_out = datetime(2024, 1, 15, 11, 0, 0, 500000, tzinfo=timezone.utc)  # 0.5 seconds
    outside_minutes = 0

    total_minutes, inside_minutes = calculate_attendance_duration(
        check_in, check_out, outside_minutes
    )

    # 60 minutes 0.5 seconds rounds to 60
    assert total_minutes == 60
    assert inside_minutes == 60
