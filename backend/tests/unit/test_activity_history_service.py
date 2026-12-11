"""Comprehensive unit tests for app/services/activity_history_service.py"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.services import activity_history_service
from app.models.activity_history import ActivityHistory, HistoryCategory, ActivityType
from app.schemas.activity_history import ActivityHistoryRead, ActivityHistoryListResponse


# ============================================================================
# TEST FIXTURES
# ============================================================================

@pytest.fixture
def user_id():
    """Generate a test user ID."""
    return uuid4()


@pytest.fixture
def event_id():
    """Generate a test event ID."""
    return uuid4()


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


@pytest.fixture
def mock_history_record(user_id, event_id, attendance_id, base_datetime):
    """Create a mock ActivityHistory record."""
    record = MagicMock(spec=ActivityHistory)
    record.id = uuid4()
    record.user_id = user_id
    record.event_id = event_id
    record.attendance_id = attendance_id
    record.category = HistoryCategory.ATTENDANCE
    record.activity_type = ActivityType.CHECK_IN
    record.title = "Check In"
    record.description = "Member checked in"
    record.extra_data = None
    record.created_at = base_datetime
    return record


@pytest.fixture
def mock_history_records_list(user_id, base_datetime):
    """Create a list of mock ActivityHistory records."""
    records = []
    for i in range(5):
        record = MagicMock(spec=ActivityHistory)
        record.id = uuid4()
        record.user_id = user_id
        record.event_id = uuid4()
        record.attendance_id = None
        record.category = HistoryCategory.ATTENDANCE
        record.activity_type = ActivityType.CHECK_IN if i % 2 == 0 else ActivityType.CHECK_OUT
        record.title = f"Activity {i}"
        record.description = f"Description {i}"
        record.extra_data = None
        # Create descending order by date (newest first)
        record.created_at = base_datetime + timedelta(hours=-(i * 1))
        records.append(record)
    return records


# ============================================================================
# get_member_history Tests
# ============================================================================

@pytest.mark.asyncio
async def test_get_member_history_success(mock_db_session, user_id, mock_history_records_list, base_datetime):
    """Test: Returns paginated history for member with default pagination."""
    # Setup mock
    mock_count_result = MagicMock()
    mock_count_result.scalar.return_value = 5

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = mock_history_records_list[:1]

    # First call for count, second for data
    mock_db_session.execute.side_effect = [mock_count_result, mock_result]

    result = await activity_history_service.get_member_history(mock_db_session, user_id)

    assert isinstance(result, ActivityHistoryListResponse)
    assert result.total == 5
    assert result.page == 1
    assert result.page_size == 50


@pytest.mark.asyncio
async def test_get_member_history_pagination(mock_db_session, user_id, mock_history_records_list):
    """Test: Correctly applies pagination."""
    # Setup mock
    mock_count_result = MagicMock()
    mock_count_result.scalar.return_value = 10

    # Return subset for page 2
    mock_result = MagicMock()
    mock_result.scalars().all.return_value = mock_history_records_list[:2]

    mock_db_session.execute.side_effect = [mock_count_result, mock_result]

    result = await activity_history_service.get_member_history(
        mock_db_session,
        user_id,
        page=2,
        page_size=2
    )

    assert result.total == 10
    assert result.page == 2
    assert result.page_size == 2
    assert len(result.items) == 2


@pytest.mark.asyncio
async def test_get_member_history_filter_by_category(mock_db_session, user_id, mock_history_records_list):
    """Test: Filters history by category."""
    # Setup mock
    mock_count_result = MagicMock()
    mock_count_result.scalar.return_value = 3

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = mock_history_records_list[:1]

    mock_db_session.execute.side_effect = [mock_count_result, mock_result]

    result = await activity_history_service.get_member_history(
        mock_db_session,
        user_id,
        category=HistoryCategory.ATTENDANCE
    )

    assert result.total == 3
    mock_db_session.execute.assert_called()


@pytest.mark.asyncio
async def test_get_member_history_filter_by_activity_type(mock_db_session, user_id, mock_history_records_list):
    """Test: Filters history by activity type."""
    # Setup mock
    mock_count_result = MagicMock()
    mock_count_result.scalar.return_value = 2

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = mock_history_records_list[:1]

    mock_db_session.execute.side_effect = [mock_count_result, mock_result]

    result = await activity_history_service.get_member_history(
        mock_db_session,
        user_id,
        activity_type=ActivityType.CHECK_IN
    )

    assert result.total == 2


@pytest.mark.asyncio
async def test_get_member_history_filter_by_event_id(mock_db_session, user_id, event_id, mock_history_records_list):
    """Test: Filters history by event ID."""
    # Setup mock
    mock_count_result = MagicMock()
    mock_count_result.scalar.return_value = 1

    mock_record = mock_history_records_list[0]
    mock_record.event_id = event_id

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = [mock_record]

    mock_db_session.execute.side_effect = [mock_count_result, mock_result]

    result = await activity_history_service.get_member_history(
        mock_db_session,
        user_id,
        event_id=event_id
    )

    assert result.total == 1
    assert result.items[0].event_id == event_id


@pytest.mark.asyncio
async def test_get_member_history_filter_by_from_date(mock_db_session, user_id, mock_history_records_list, base_datetime):
    """Test: Filters history by from_date."""
    from_date = base_datetime + timedelta(hours=1)

    # Setup mock
    mock_count_result = MagicMock()
    mock_count_result.scalar.return_value = 2

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = mock_history_records_list[:1]

    mock_db_session.execute.side_effect = [mock_count_result, mock_result]

    result = await activity_history_service.get_member_history(
        mock_db_session,
        user_id,
        from_date=from_date
    )

    assert result.total == 2


@pytest.mark.asyncio
async def test_get_member_history_filter_by_to_date(mock_db_session, user_id, mock_history_records_list, base_datetime):
    """Test: Filters history by to_date."""
    to_date = base_datetime - timedelta(hours=1)

    # Setup mock
    mock_count_result = MagicMock()
    mock_count_result.scalar.return_value = 3

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = mock_history_records_list[:2]

    mock_db_session.execute.side_effect = [mock_count_result, mock_result]

    result = await activity_history_service.get_member_history(
        mock_db_session,
        user_id,
        to_date=to_date
    )

    assert result.total == 3


@pytest.mark.asyncio
async def test_get_member_history_combined_filters(mock_db_session, user_id, event_id, base_datetime):
    """Test: Applies multiple filters simultaneously."""
    from_date = base_datetime - timedelta(days=1)
    to_date = base_datetime + timedelta(days=1)

    # Setup mock
    mock_count_result = MagicMock()
    mock_count_result.scalar.return_value = 1

    mock_record = MagicMock(spec=ActivityHistory)
    mock_record.id = uuid4()
    mock_record.user_id = user_id
    mock_record.event_id = event_id
    mock_record.attendance_id = None
    mock_record.category = HistoryCategory.ATTENDANCE
    mock_record.activity_type = ActivityType.CHECK_IN
    mock_record.title = "Check In"
    mock_record.description = "Filtered"
    mock_record.extra_data = None
    mock_record.created_at = base_datetime

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = [mock_record]

    mock_db_session.execute.side_effect = [mock_count_result, mock_result]

    result = await activity_history_service.get_member_history(
        mock_db_session,
        user_id,
        category=HistoryCategory.ATTENDANCE,
        activity_type=ActivityType.CHECK_IN,
        event_id=event_id,
        from_date=from_date,
        to_date=to_date
    )

    assert result.total == 1
    assert result.items[0].activity_type == ActivityType.CHECK_IN


@pytest.mark.asyncio
async def test_get_member_history_empty_results(mock_db_session, user_id):
    """Test: Returns empty list when no records match filters."""
    # Setup mock
    mock_count_result = MagicMock()
    mock_count_result.scalar.return_value = 0

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = []

    mock_db_session.execute.side_effect = [mock_count_result, mock_result]

    result = await activity_history_service.get_member_history(mock_db_session, user_id)

    assert result.total == 0
    assert result.items == []


@pytest.mark.asyncio
async def test_get_member_history_ordering_newest_first(mock_db_session, user_id):
    """Test: Returns records ordered by created_at descending (newest first)."""
    # Create records with specific dates - must set all required attributes for Pydantic validation
    base_id = uuid4()
    
    record1 = MagicMock(spec=ActivityHistory)
    record1.id = uuid4()
    record1.user_id = user_id
    record1.event_id = None
    record1.attendance_id = None
    record1.category = HistoryCategory.ATTENDANCE
    record1.activity_type = ActivityType.CHECK_IN
    record1.title = "Record 1"
    record1.description = "Description 1"
    record1.extra_data = None
    record1.created_at = datetime(2024, 1, 15, 15, 0, 0, tzinfo=timezone.utc)

    record2 = MagicMock(spec=ActivityHistory)
    record2.id = uuid4()
    record2.user_id = user_id
    record2.event_id = None
    record2.attendance_id = None
    record2.category = HistoryCategory.ATTENDANCE
    record2.activity_type = ActivityType.CHECK_OUT
    record2.title = "Record 2"
    record2.description = "Description 2"
    record2.extra_data = None
    record2.created_at = datetime(2024, 1, 15, 14, 0, 0, tzinfo=timezone.utc)

    record3 = MagicMock(spec=ActivityHistory)
    record3.id = uuid4()
    record3.user_id = user_id
    record3.event_id = None
    record3.attendance_id = None
    record3.category = HistoryCategory.ATTENDANCE
    record3.activity_type = ActivityType.PRESENCE_OK
    record3.title = "Record 3"
    record3.description = "Description 3"
    record3.extra_data = None
    record3.created_at = datetime(2024, 1, 15, 13, 0, 0, tzinfo=timezone.utc)

    # Setup mock (already in descending order)
    mock_count_result = MagicMock()
    mock_count_result.scalar.return_value = 3

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = [record1, record2, record3]

    mock_db_session.execute.side_effect = [mock_count_result, mock_result]

    result = await activity_history_service.get_member_history(mock_db_session, user_id)

    # Verify order is newest first
    assert result.items[0].created_at > result.items[1].created_at
    assert result.items[1].created_at > result.items[2].created_at


@pytest.mark.asyncio
async def test_get_member_history_with_extra_data(mock_db_session, user_id):
    """Test: Includes extra_data in response when present."""
    # Create record with extra_data
    record = MagicMock(spec=ActivityHistory)
    record.id = uuid4()
    record.user_id = user_id
    record.event_id = uuid4()
    record.attendance_id = None
    record.category = HistoryCategory.ACTIVITY
    record.activity_type = ActivityType.ACTIVITY_COMPLETED
    record.title = "Activity Completed"
    record.description = "Completed activity"
    record.extra_data = {"score": 95, "completion_time": "2 hours"}
    record.created_at = datetime.now(timezone.utc)

    # Setup mock
    mock_count_result = MagicMock()
    mock_count_result.scalar.return_value = 1

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = [record]

    mock_db_session.execute.side_effect = [mock_count_result, mock_result]

    result = await activity_history_service.get_member_history(mock_db_session, user_id)

    assert result.items[0].extra_data == {"score": 95, "completion_time": "2 hours"}


@pytest.mark.asyncio
async def test_get_member_history_with_attendance_id(mock_db_session, user_id, attendance_id):
    """Test: Includes attendance_id in response when present."""
    record = MagicMock(spec=ActivityHistory)
    record.id = uuid4()
    record.user_id = user_id
    record.event_id = None
    record.attendance_id = attendance_id
    record.category = HistoryCategory.ATTENDANCE
    record.activity_type = ActivityType.CHECK_IN
    record.title = "Check In"
    record.description = "Checked in"
    record.extra_data = None
    record.created_at = datetime.now(timezone.utc)

    # Setup mock
    mock_count_result = MagicMock()
    mock_count_result.scalar.return_value = 1

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = [record]

    mock_db_session.execute.side_effect = [mock_count_result, mock_result]

    result = await activity_history_service.get_member_history(mock_db_session, user_id)

    assert result.items[0].attendance_id == attendance_id


# ============================================================================
# create_history_record Tests
# ============================================================================

@pytest.mark.asyncio
async def test_create_history_record_success(mock_db_session, user_id, base_datetime):
    """Test: Successfully creates a new history record."""
    # Setup mock
    new_record = MagicMock(spec=ActivityHistory)
    new_record.id = uuid4()
    new_record.user_id = user_id
    new_record.event_id = None
    new_record.attendance_id = None
    new_record.category = HistoryCategory.ATTENDANCE
    new_record.activity_type = ActivityType.CHECK_IN
    new_record.title = "Check In"
    new_record.description = "Member checked in"
    new_record.extra_data = None
    new_record.created_at = base_datetime

    result = await activity_history_service.create_history_record(
        mock_db_session,
        user_id,
        HistoryCategory.ATTENDANCE,
        ActivityType.CHECK_IN,
        "Check In",
        "Member checked in"
    )

    # Verify database operations
    mock_db_session.add.assert_called_once()
    mock_db_session.commit.assert_called_once()
    mock_db_session.refresh.assert_called_once()


@pytest.mark.asyncio
async def test_create_history_record_with_event_id(mock_db_session, user_id, event_id, base_datetime):
    """Test: Creates record with event_id."""
    result = await activity_history_service.create_history_record(
        mock_db_session,
        user_id,
        HistoryCategory.ATTENDANCE,
        ActivityType.CHECK_IN,
        "Check In",
        "Member checked in",
        event_id=event_id
    )

    mock_db_session.add.assert_called_once()
    mock_db_session.commit.assert_called_once()
    mock_db_session.refresh.assert_called_once()


@pytest.mark.asyncio
async def test_create_history_record_with_attendance_id(mock_db_session, user_id, attendance_id):
    """Test: Creates record with attendance_id."""
    result = await activity_history_service.create_history_record(
        mock_db_session,
        user_id,
        HistoryCategory.ATTENDANCE,
        ActivityType.CHECK_IN,
        "Check In",
        "Member checked in",
        attendance_id=attendance_id
    )

    mock_db_session.add.assert_called_once()
    mock_db_session.commit.assert_called_once()
    mock_db_session.refresh.assert_called_once()


@pytest.mark.asyncio
async def test_create_history_record_with_extra_data(mock_db_session, user_id):
    """Test: Creates record with extra_data."""
    extra_data = {"latitude": 17.385144, "longitude": 78.486571}

    result = await activity_history_service.create_history_record(
        mock_db_session,
        user_id,
        HistoryCategory.ATTENDANCE,
        ActivityType.CHECK_IN,
        "Check In",
        "Member checked in",
        extra_data=extra_data
    )

    mock_db_session.add.assert_called_once()
    mock_db_session.commit.assert_called_once()
    mock_db_session.refresh.assert_called_once()


@pytest.mark.asyncio
async def test_create_history_record_all_optional_fields(mock_db_session, user_id, event_id, attendance_id):
    """Test: Creates record with all optional fields."""
    extra_data = {"status": "active", "duration": 120}

    result = await activity_history_service.create_history_record(
        mock_db_session,
        user_id,
        HistoryCategory.EMERGENCY,
        ActivityType.EMERGENCY_CREATED,
        "Emergency Created",
        "Emergency ticket created",
        event_id=event_id,
        attendance_id=attendance_id,
        extra_data=extra_data
    )

    mock_db_session.add.assert_called_once()
    mock_db_session.commit.assert_called_once()
    mock_db_session.refresh.assert_called_once()


@pytest.mark.asyncio
async def test_create_history_record_different_categories(mock_db_session, user_id):
    """Test: Creates records for all history categories."""
    categories = [
        HistoryCategory.ATTENDANCE,
        HistoryCategory.PRESENCE,
        HistoryCategory.ACTIVITY,
        HistoryCategory.EMERGENCY,
        HistoryCategory.ADMIN
    ]

    for category in categories:
        await activity_history_service.create_history_record(
            mock_db_session,
            user_id,
            category,
            ActivityType.CHECK_IN,
            f"Title for {category}",
            f"Description for {category}"
        )

    assert mock_db_session.add.call_count == len(categories)
    assert mock_db_session.commit.call_count == len(categories)


@pytest.mark.asyncio
async def test_create_history_record_different_activity_types(mock_db_session, user_id):
    """Test: Creates records for various activity types."""
    activity_types = [
        ActivityType.CHECK_IN,
        ActivityType.CHECK_OUT,
        ActivityType.ACTIVITY_COMPLETED,
        ActivityType.EMERGENCY_APPROVED,
        ActivityType.BLOCK_APPLIED
    ]

    for activity_type in activity_types:
        await activity_history_service.create_history_record(
            mock_db_session,
            user_id,
            HistoryCategory.ATTENDANCE,
            activity_type,
            f"Title for {activity_type}",
            f"Description for {activity_type}"
        )

    assert mock_db_session.add.call_count == len(activity_types)
    assert mock_db_session.commit.call_count == len(activity_types)


@pytest.mark.asyncio
async def test_create_history_record_database_commit_refresh(mock_db_session, user_id):
    """Test: Verifies database commit and refresh operations."""
    # Track call order
    call_order = []
    mock_db_session.add.side_effect = lambda x: call_order.append("add")
    mock_db_session.commit.side_effect = lambda: call_order.append("commit")
    mock_db_session.refresh.side_effect = lambda x: call_order.append("refresh")

    await activity_history_service.create_history_record(
        mock_db_session,
        user_id,
        HistoryCategory.ATTENDANCE,
        ActivityType.CHECK_IN,
        "Check In",
        "Member checked in"
    )

    # Verify operations occur in correct order
    assert call_order == ["add", "commit", "refresh"]


@pytest.mark.asyncio
async def test_create_history_record_with_none_optional_fields(mock_db_session, user_id):
    """Test: Creates record when optional fields are explicitly None."""
    result = await activity_history_service.create_history_record(
        mock_db_session,
        user_id,
        HistoryCategory.ATTENDANCE,
        ActivityType.CHECK_IN,
        "Check In",
        "Member checked in",
        event_id=None,
        attendance_id=None,
        extra_data=None
    )

    mock_db_session.add.assert_called_once()
    mock_db_session.commit.assert_called_once()
    mock_db_session.refresh.assert_called_once()


@pytest.mark.asyncio
async def test_create_history_record_returns_created_record(mock_db_session, user_id):
    """Test: Returns the created record after commit and refresh."""
    # Setup mock to simulate db.refresh updating the record
    created_record = MagicMock(spec=ActivityHistory)
    created_record.id = uuid4()
    created_record.user_id = user_id

    def refresh_side_effect(record):
        # Simulate refresh updating the record object
        record.id = created_record.id
        record.created_at = datetime.now(timezone.utc)

    mock_db_session.refresh.side_effect = refresh_side_effect

    result = await activity_history_service.create_history_record(
        mock_db_session,
        user_id,
        HistoryCategory.ATTENDANCE,
        ActivityType.CHECK_IN,
        "Check In",
        "Member checked in"
    )

    mock_db_session.add.assert_called_once()
    mock_db_session.commit.assert_called_once()
    mock_db_session.refresh.assert_called_once()
