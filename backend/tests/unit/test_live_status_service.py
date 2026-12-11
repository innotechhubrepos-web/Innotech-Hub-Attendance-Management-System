"""Comprehensive unit tests for app/services/live_status_service.py"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.services.live_status_service import get_session_live_status
from app.models.session import Session, SessionStatus
from app.models.attendance import AttendanceRecord, AttendanceStatus
from app.models.presence_event import PresenceEvent, PresenceStatus
from app.models.user import User, UserRole


# ============================================================================
# TEST FIXTURES
# ============================================================================

@pytest.fixture
def session_id():
    """Generate a test session ID."""
    return uuid4()


@pytest.fixture
def mock_db_session():
    """Create a mock AsyncSession."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def base_datetime():
    """Create a base datetime with timezone."""
    return datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)


@pytest.fixture
def mock_session(session_id, base_datetime):
    """Create a mock Session."""
    session = MagicMock(spec=Session)
    session.id = session_id
    session.title = "Test Session"
    session.status = SessionStatus.OPEN
    return session


@pytest.fixture
def mock_user():
    """Create a mock User."""
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.full_name = "John Doe"
    user.email = "john@example.com"
    user.role = UserRole.MEMBER
    return user


@pytest.fixture
def mock_attendance_record(session_id, base_datetime):
    """Create a mock AttendanceRecord."""
    attendance = MagicMock(spec=AttendanceRecord)
    attendance.id = uuid4()
    attendance.session_id = session_id
    attendance.member_id = uuid4()
    attendance.check_in_time = base_datetime
    attendance.check_out_time = None
    attendance.attendance_duration_minutes = None
    attendance.outside_duration_minutes = None
    attendance.checked_out = False
    return attendance


@pytest.fixture
def mock_presence_event(base_datetime):
    """Create a mock PresenceEvent."""
    event = MagicMock(spec=PresenceEvent)
    event.id = uuid4()
    event.status = PresenceStatus.ACTIVE
    event.inside_boundary = True
    event.recorded_at = base_datetime + timedelta(minutes=5)
    return event


# ============================================================================
# get_session_live_status Tests
# ============================================================================

@pytest.mark.asyncio
async def test_get_session_live_status_session_not_found(mock_db_session, session_id):
    """Test: Raises HTTPException when session not found."""
    # Mock session query to return None
    session_result = MagicMock()
    session_result.scalar_one_or_none.return_value = None
    mock_db_session.execute.return_value = session_result

    with pytest.raises(HTTPException) as exc_info:
        await get_session_live_status(session_id, mock_db_session)

    assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
    assert exc_info.value.detail["code"] == "NOT_FOUND"
    assert "Session not found" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_get_session_live_status_no_attendance_records(
    mock_db_session, session_id, mock_session, base_datetime
):
    """Test: Returns session info with empty members list when no attendance records."""
    # Mock session query
    session_result = MagicMock()
    session_result.scalar_one_or_none.return_value = mock_session
    
    # Mock attendance query returning empty list
    attendance_result = MagicMock()
    attendance_result.scalars().all.return_value = []
    
    call_count = 0
    def execute_side_effect(query):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return session_result
        else:
            return attendance_result
    
    mock_db_session.execute.side_effect = execute_side_effect

    result = await get_session_live_status(session_id, mock_db_session)

    assert result["session_id"] == session_id
    assert result["session_title"] == "Test Session"
    assert result["session_status"] == "open"
    assert result["total_checked_in"] == 0
    assert result["currently_inside"] == 0
    assert result["currently_outside"] == 0
    assert result["checked_out_count"] == 0
    assert result["members"] == []


@pytest.mark.asyncio
async def test_get_session_live_status_member_active_inside(
    mock_db_session, session_id, mock_session, mock_user, 
    mock_attendance_record, mock_presence_event, base_datetime
):
    """Test: Returns correct status for member ACTIVE and inside boundary."""
    # Setup
    mock_presence_event.status = PresenceStatus.ACTIVE
    mock_presence_event.inside_boundary = True
    
    session_result = MagicMock()
    session_result.scalar_one_or_none.return_value = mock_session
    
    attendance_result = MagicMock()
    attendance_result.scalars().all.return_value = [mock_attendance_record]
    
    user_result = MagicMock()
    user_result.scalar_one.return_value = mock_user
    
    presence_result = MagicMock()
    presence_result.scalar_one_or_none.return_value = mock_presence_event
    
    execute_calls = [session_result, attendance_result, user_result, presence_result]
    mock_db_session.execute.side_effect = execute_calls

    result = await get_session_live_status(session_id, mock_db_session)

    assert result["total_checked_in"] == 1
    assert result["currently_inside"] == 1
    assert result["currently_outside"] == 0
    assert result["checked_out_count"] == 0
    
    member = result["members"][0]
    assert member["member_name"] == "John Doe"
    assert member["current_status"] == "ACTIVE"
    assert member["inside_boundary"] is True


@pytest.mark.asyncio
async def test_get_session_live_status_member_outside(
    mock_db_session, session_id, mock_session, mock_user,
    mock_attendance_record, mock_presence_event, base_datetime
):
    """Test: Returns correct status for member OUTSIDE boundary."""
    # Setup
    mock_presence_event.status = PresenceStatus.OUTSIDE
    mock_presence_event.inside_boundary = False
    
    session_result = MagicMock()
    session_result.scalar_one_or_none.return_value = mock_session
    
    attendance_result = MagicMock()
    attendance_result.scalars().all.return_value = [mock_attendance_record]
    
    user_result = MagicMock()
    user_result.scalar_one.return_value = mock_user
    
    presence_result = MagicMock()
    presence_result.scalar_one_or_none.return_value = mock_presence_event
    
    execute_calls = [session_result, attendance_result, user_result, presence_result]
    mock_db_session.execute.side_effect = execute_calls

    result = await get_session_live_status(session_id, mock_db_session)

    assert result["currently_inside"] == 0
    assert result["currently_outside"] == 1
    
    member = result["members"][0]
    assert member["current_status"] == "OUTSIDE"
    assert member["inside_boundary"] is False


@pytest.mark.asyncio
async def test_get_session_live_status_member_checked_out(
    mock_db_session, session_id, mock_session, mock_user,
    mock_attendance_record, base_datetime
):
    """Test: Returns correct status for checked-out member."""
    # Setup
    mock_attendance_record.checked_out = True
    mock_attendance_record.check_out_time = base_datetime + timedelta(hours=1)
    mock_attendance_record.attendance_duration_minutes = 60
    mock_attendance_record.outside_duration_minutes = 10
    
    session_result = MagicMock()
    session_result.scalar_one_or_none.return_value = mock_session
    
    attendance_result = MagicMock()
    attendance_result.scalars().all.return_value = [mock_attendance_record]
    
    user_result = MagicMock()
    user_result.scalar_one.return_value = mock_user
    
    # Presence event query result (for checked-out member, may or may not exist)
    presence_result = MagicMock()
    presence_result.scalar_one_or_none.return_value = None
    
    execute_calls = [session_result, attendance_result, user_result, presence_result]
    mock_db_session.execute.side_effect = execute_calls

    result = await get_session_live_status(session_id, mock_db_session)

    assert result["checked_out_count"] == 1
    assert result["currently_inside"] == 0
    assert result["currently_outside"] == 0
    
    member = result["members"][0]
    assert member["current_status"] == "CHECKED_OUT"
    assert member["checked_out"] is True


@pytest.mark.asyncio
async def test_get_session_live_status_member_no_presence_events(
    mock_db_session, session_id, mock_session, mock_user,
    mock_attendance_record, base_datetime
):
    """Test: Returns ACTIVE status when no presence events exist (just checked in)."""
    # Setup
    session_result = MagicMock()
    session_result.scalar_one_or_none.return_value = mock_session
    
    attendance_result = MagicMock()
    attendance_result.scalars().all.return_value = [mock_attendance_record]
    
    user_result = MagicMock()
    user_result.scalar_one.return_value = mock_user
    
    # No presence events
    presence_result = MagicMock()
    presence_result.scalar_one_or_none.return_value = None
    
    execute_calls = [session_result, attendance_result, user_result, presence_result]
    mock_db_session.execute.side_effect = execute_calls

    result = await get_session_live_status(session_id, mock_db_session)

    assert result["currently_inside"] == 1
    assert result["currently_outside"] == 0
    
    member = result["members"][0]
    assert member["current_status"] == "ACTIVE"
    assert member["inside_boundary"] is True
    assert member["last_location_update"] is None


@pytest.mark.asyncio
async def test_get_session_live_status_multiple_members_mixed_states(
    mock_db_session, session_id, mock_session, base_datetime
):
    """Test: Correctly aggregates multiple members with different statuses."""
    # Create three members with different statuses
    user1 = MagicMock(spec=User)
    user1.id = uuid4()
    user1.full_name = "Member 1"
    
    user2 = MagicMock(spec=User)
    user2.id = uuid4()
    user2.full_name = "Member 2"
    
    user3 = MagicMock(spec=User)
    user3.id = uuid4()
    user3.full_name = "Member 3"
    
    # Attendance records
    attendance1 = MagicMock(spec=AttendanceRecord)
    attendance1.id = uuid4()
    attendance1.session_id = session_id
    attendance1.member_id = user1.id
    attendance1.check_in_time = base_datetime
    attendance1.checked_out = False
    attendance1.attendance_duration_minutes = None
    attendance1.outside_duration_minutes = None
    
    attendance2 = MagicMock(spec=AttendanceRecord)
    attendance2.id = uuid4()
    attendance2.session_id = session_id
    attendance2.member_id = user2.id
    attendance2.check_in_time = base_datetime
    attendance2.checked_out = False
    attendance2.attendance_duration_minutes = None
    attendance2.outside_duration_minutes = None
    
    attendance3 = MagicMock(spec=AttendanceRecord)
    attendance3.id = uuid4()
    attendance3.session_id = session_id
    attendance3.member_id = user3.id
    attendance3.check_in_time = base_datetime
    attendance3.checked_out = True
    attendance3.check_out_time = base_datetime + timedelta(hours=1)
    attendance3.attendance_duration_minutes = 60
    attendance3.outside_duration_minutes = 5
    
    # Presence events
    event1 = MagicMock(spec=PresenceEvent)
    event1.status = PresenceStatus.ACTIVE
    event1.inside_boundary = True
    event1.recorded_at = base_datetime + timedelta(minutes=5)
    
    event2 = MagicMock(spec=PresenceEvent)
    event2.status = PresenceStatus.OUTSIDE
    event2.inside_boundary = False
    event2.recorded_at = base_datetime + timedelta(minutes=10)
    
    # Setup queries
    session_result = MagicMock()
    session_result.scalar_one_or_none.return_value = mock_session
    
    attendance_result = MagicMock()
    attendance_result.scalars().all.return_value = [attendance1, attendance2, attendance3]
    
    # Build execute calls with proper result objects
    execute_calls = [
        session_result,
        attendance_result,
        # User 1 query
        MagicMock(scalar_one=MagicMock(return_value=user1)),
        # Presence event query for User 1
        MagicMock(scalar_one_or_none=MagicMock(return_value=event1)),
        # User 2 query
        MagicMock(scalar_one=MagicMock(return_value=user2)),
        # Presence event query for User 2
        MagicMock(scalar_one_or_none=MagicMock(return_value=event2)),
        # User 3 query
        MagicMock(scalar_one=MagicMock(return_value=user3)),
        # Presence event query for User 3 (may not execute since checked_out, but prepare anyway)
        MagicMock(scalar_one_or_none=MagicMock(return_value=None)),
    ]
    mock_db_session.execute.side_effect = execute_calls

    result = await get_session_live_status(session_id, mock_db_session)

    assert result["total_checked_in"] == 3
    assert result["currently_inside"] == 1
    assert result["currently_outside"] == 1
    assert result["checked_out_count"] == 1
    assert len(result["members"]) == 3


@pytest.mark.asyncio
async def test_get_session_live_status_member_with_duration_minutes(
    mock_db_session, session_id, mock_session, mock_user,
    mock_attendance_record, mock_presence_event, base_datetime
):
    """Test: Includes duration minutes in member status."""
    # Setup
    mock_attendance_record.attendance_duration_minutes = 45
    mock_attendance_record.outside_duration_minutes = 8
    
    session_result = MagicMock()
    session_result.scalar_one_or_none.return_value = mock_session
    
    attendance_result = MagicMock()
    attendance_result.scalars().all.return_value = [mock_attendance_record]
    
    user_result = MagicMock()
    user_result.scalar_one.return_value = mock_user
    
    presence_result = MagicMock()
    presence_result.scalar_one_or_none.return_value = mock_presence_event
    
    execute_calls = [session_result, attendance_result, user_result, presence_result]
    mock_db_session.execute.side_effect = execute_calls

    result = await get_session_live_status(session_id, mock_db_session)

    member = result["members"][0]
    assert member["attendance_duration_minutes"] == 45
    assert member["outside_duration_minutes"] == 8


@pytest.mark.asyncio
async def test_get_session_live_status_member_left_status(
    mock_db_session, session_id, mock_session, mock_user,
    mock_attendance_record, mock_presence_event, base_datetime
):
    """Test: Correctly shows LEFT status."""
    # Setup
    mock_presence_event.status = PresenceStatus.LEFT
    mock_presence_event.inside_boundary = False
    
    session_result = MagicMock()
    session_result.scalar_one_or_none.return_value = mock_session
    
    attendance_result = MagicMock()
    attendance_result.scalars().all.return_value = [mock_attendance_record]
    
    user_result = MagicMock()
    user_result.scalar_one.return_value = mock_user
    
    presence_result = MagicMock()
    presence_result.scalar_one_or_none.return_value = mock_presence_event
    
    execute_calls = [session_result, attendance_result, user_result, presence_result]
    mock_db_session.execute.side_effect = execute_calls

    result = await get_session_live_status(session_id, mock_db_session)

    member = result["members"][0]
    assert member["current_status"] == "LEFT"


@pytest.mark.asyncio
async def test_get_session_live_status_response_structure(
    mock_db_session, session_id, mock_session, mock_user,
    mock_attendance_record, mock_presence_event, base_datetime
):
    """Test: Response contains all required fields."""
    # Setup
    session_result = MagicMock()
    session_result.scalar_one_or_none.return_value = mock_session
    
    attendance_result = MagicMock()
    attendance_result.scalars().all.return_value = [mock_attendance_record]
    
    user_result = MagicMock()
    user_result.scalar_one.return_value = mock_user
    
    presence_result = MagicMock()
    presence_result.scalar_one_or_none.return_value = mock_presence_event
    
    execute_calls = [session_result, attendance_result, user_result, presence_result]
    mock_db_session.execute.side_effect = execute_calls

    result = await get_session_live_status(session_id, mock_db_session)

    # Verify top-level structure
    assert "session_id" in result
    assert "session_title" in result
    assert "session_status" in result
    assert "total_checked_in" in result
    assert "currently_inside" in result
    assert "currently_outside" in result
    assert "checked_out_count" in result
    assert "members" in result
    assert "last_updated" in result
    
    # Verify member structure
    member = result["members"][0]
    assert "attendance_id" in member
    assert "member_id" in member
    assert "member_name" in member
    assert "check_in_time" in member
    assert "check_out_time" in member
    assert "current_status" in member
    assert "inside_boundary" in member
    assert "last_location_update" in member
    assert "attendance_duration_minutes" in member
    assert "outside_duration_minutes" in member
    assert "checked_out" in member


@pytest.mark.asyncio
async def test_get_session_live_status_ordering_by_check_in(
    mock_db_session, session_id, mock_session, base_datetime
):
    """Test: Attendance records are ordered by check-in time."""
    # Create users
    user1 = MagicMock(spec=User)
    user1.id = uuid4()
    user1.full_name = "Early Member"
    
    user2 = MagicMock(spec=User)
    user2.id = uuid4()
    user2.full_name = "Late Member"
    
    # Create attendance records with different check-in times
    attendance1 = MagicMock(spec=AttendanceRecord)
    attendance1.id = uuid4()
    attendance1.session_id = session_id
    attendance1.member_id = user1.id
    attendance1.check_in_time = base_datetime + timedelta(minutes=10)
    attendance1.checked_out = False
    attendance1.attendance_duration_minutes = None
    attendance1.outside_duration_minutes = None
    
    attendance2 = MagicMock(spec=AttendanceRecord)
    attendance2.id = uuid4()
    attendance2.session_id = session_id
    attendance2.member_id = user2.id
    attendance2.check_in_time = base_datetime  # Earlier check-in
    attendance2.checked_out = False
    attendance2.attendance_duration_minutes = None
    attendance2.outside_duration_minutes = None
    
    # Presence events
    event = MagicMock(spec=PresenceEvent)
    event.status = PresenceStatus.ACTIVE
    event.inside_boundary = True
    event.recorded_at = base_datetime + timedelta(minutes=5)
    
    # Setup
    session_result = MagicMock()
    session_result.scalar_one_or_none.return_value = mock_session
    
    attendance_result = MagicMock()
    # Note: db.execute returns in order_by(check_in_time)
    attendance_result.scalars().all.return_value = [attendance2, attendance1]
    
    execute_calls = [
        session_result,
        attendance_result,
        # User 2 (earlier)
        MagicMock(scalar_one=MagicMock(return_value=user2)),
        MagicMock(scalar_one_or_none=MagicMock(return_value=event)),
        # User 1 (later)
        MagicMock(scalar_one=MagicMock(return_value=user1)),
        MagicMock(scalar_one_or_none=MagicMock(return_value=event)),
    ]
    mock_db_session.execute.side_effect = execute_calls

    result = await get_session_live_status(session_id, mock_db_session)

    # Members should be in check-in order
    assert result["members"][0]["member_name"] == "Late Member"
    assert result["members"][1]["member_name"] == "Early Member"


@pytest.mark.asyncio
async def test_get_session_live_status_presence_event_with_timezone(
    mock_db_session, session_id, mock_session, mock_user,
    mock_attendance_record, mock_presence_event, base_datetime
):
    """Test: Correctly handles presence events with timezone info."""
    # Setup with timezone-aware datetime
    mock_presence_event.recorded_at = datetime(
        2024, 1, 15, 10, 5, 0, tzinfo=timezone.utc
    )
    
    session_result = MagicMock()
    session_result.scalar_one_or_none.return_value = mock_session
    
    attendance_result = MagicMock()
    attendance_result.scalars().all.return_value = [mock_attendance_record]
    
    user_result = MagicMock()
    user_result.scalar_one.return_value = mock_user
    
    presence_result = MagicMock()
    presence_result.scalar_one_or_none.return_value = mock_presence_event
    
    execute_calls = [session_result, attendance_result, user_result, presence_result]
    mock_db_session.execute.side_effect = execute_calls

    result = await get_session_live_status(session_id, mock_db_session)

    member = result["members"][0]
    assert member["last_location_update"] == datetime(
        2024, 1, 15, 10, 5, 0, tzinfo=timezone.utc
    )
