"""Unit tests for app/services/reports_service.py"""

import pytest
from uuid import uuid4
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException

from app.services.reports_service import (
    generate_attendance_excel_without_owner_check,
    generate_attendance_excel,
    generate_activity_report_excel,
    generate_activities_bulk_excel
)


@pytest.fixture
def mock_db():
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def session_id():
    return uuid4()


@pytest.fixture
def activity_id():
    return uuid4()


@pytest.fixture
def admin_id():
    return uuid4()


@pytest.fixture
def mock_session():
    session = MagicMock()
    session.id = uuid4()
    session.title = "Test Session"
    session.date = "2026-09-08"
    session.created_by = uuid4()
    return session


@pytest.fixture
def mock_user():
    user = MagicMock()
    user.id = uuid4()
    user.full_name = "Test Member"
    user.email = "member@test.com"
    return user


@pytest.fixture
def mock_attendance():
    attendance = MagicMock()
    attendance.id = uuid4()
    attendance.member_id = uuid4()
    attendance.session_id = uuid4()
    attendance.check_in_time = "2026-09-08 09:00:00"
    attendance.check_out_time = "2026-09-08 17:00:00"
    attendance.attendance_duration_minutes = 480
    attendance.outside_duration_minutes = 30
    attendance.gps_accuracy_meters = 5.5
    attendance.final_status = MagicMock(value="PRESENT")
    attendance.checked_out = True
    attendance.photo_path = "photos/test.jpg"
    return attendance


@pytest.fixture
def mock_presence_event():
    event = MagicMock()
    event.id = uuid4()
    event.attendance_id = uuid4()
    event.event_type = MagicMock(value="ENTRY")
    event.recorded_at = "2026-09-08 09:00:00"
    event.latitude = 40.7128
    event.longitude = -74.0060
    event.accuracy = 5.0
    event.inside_boundary = True
    event.status = MagicMock(value="ACTIVE")
    return event


@pytest.fixture
def mock_activity():
    activity = MagicMock()
    activity.id = uuid4()
    activity.title = "Test Activity"
    activity.category = "LEARNING"
    activity.priority = MagicMock(value="HIGH")
    activity.status = MagicMock(value="ACTIVE")
    activity.created_at = "2026-09-08 08:00:00"
    activity.updated_at = "2026-09-08 10:00:00"
    activity.session_id = uuid4()
    activity.created_by = uuid4()
    return activity


@pytest.fixture
def mock_assignment():
    assignment = MagicMock()
    assignment.id = uuid4()
    assignment.activity_id = uuid4()
    assignment.member = MagicMock(full_name="Test Member", email="member@test.com")
    assignment.status = MagicMock(value="IN_PROGRESS")
    assignment.created_at = "2026-09-08 08:00:00"
    assignment.started_at = "2026-09-08 09:00:00"
    assignment.submitted_at = None
    assignment.verified_at = None
    assignment.progress_updates = []
    assignment.reviews = []
    return assignment


@pytest.fixture
def mock_progress_update():
    progress = MagicMock()
    progress.id = uuid4()
    progress.title = "Progress 1"
    progress.description = "First progress update"
    progress.created_at = "2026-09-08 10:00:00"
    progress.evidence_items = []
    return progress


@pytest.fixture
def mock_evidence():
    evidence = MagicMock()
    evidence.id = uuid4()
    evidence.evidence_type = "PHOTO"
    evidence.file_path = "evidence/photo1.jpg"
    evidence.file_size_bytes = 2048000
    evidence.created_at = "2026-09-08 10:00:00"
    return evidence


@pytest.fixture
def mock_review():
    review = MagicMock()
    review.id = uuid4()
    review.decision = MagicMock(value="APPROVED")
    review.remarks = "Great work!"
    review.reviewed_at = "2026-09-08 15:00:00"
    review.reviewer = MagicMock(full_name="Reviewer", email="reviewer@test.com")
    return review


@pytest.mark.asyncio
async def test_generate_attendance_excel_without_owner_check_success(
    mock_db, session_id, mock_session, mock_attendance, mock_user, mock_presence_event
):
    """Test successful attendance Excel generation."""
    
    mock_session_result = AsyncMock()
    mock_session_result.scalar_one_or_none = MagicMock(return_value=mock_session)
    mock_db.execute = AsyncMock(return_value=mock_session_result)
    
    mock_attendance.member_id = mock_user.id
    mock_attendance_result = AsyncMock()
    mock_attendance_result.all = MagicMock(return_value=[(mock_attendance, mock_user)])
    
    mock_presence_result = AsyncMock()
    mock_presence_result.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_presence_event])))
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            return mock_session_result
        elif call_count[0] == 2:
            return mock_attendance_result
        else:
            return mock_presence_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    result = await generate_attendance_excel_without_owner_check(session_id, mock_db)
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0


@pytest.mark.asyncio
async def test_generate_attendance_excel_without_owner_check_session_not_found(mock_db, session_id):
    """Test with session not found."""
    
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=None)
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    with pytest.raises(HTTPException) as exc_info:
        await generate_attendance_excel_without_owner_check(session_id, mock_db)
    
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_generate_attendance_excel_without_owner_check_empty_records(
    mock_db, session_id, mock_session
):
    """Test with no attendance records."""
    
    mock_session_result = AsyncMock()
    mock_session_result.scalar_one_or_none = MagicMock(return_value=mock_session)
    
    mock_attendance_result = AsyncMock()
    mock_attendance_result.all = MagicMock(return_value=[])
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            return mock_session_result
        else:
            return mock_attendance_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    result = await generate_attendance_excel_without_owner_check(session_id, mock_db)
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0


@pytest.mark.asyncio
async def test_generate_attendance_excel_success(
    mock_db, session_id, admin_id, mock_session, mock_attendance, mock_user, mock_presence_event
):
    """Test attendance Excel with owner check."""
    
    mock_session.created_by = admin_id
    
    mock_session_result = AsyncMock()
    mock_session_result.scalar_one_or_none = MagicMock(return_value=mock_session)
    mock_db.execute = AsyncMock(return_value=mock_session_result)
    
    mock_attendance.member_id = mock_user.id
    mock_attendance_result = AsyncMock()
    mock_attendance_result.all = MagicMock(return_value=[(mock_attendance, mock_user)])
    
    mock_presence_result = AsyncMock()
    mock_presence_result.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_presence_event])))
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            return mock_session_result
        elif call_count[0] == 2:
            return mock_attendance_result
        else:
            return mock_presence_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    result = await generate_attendance_excel(session_id, admin_id, mock_db)
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0


@pytest.mark.asyncio
async def test_generate_attendance_excel_session_not_found(mock_db, session_id, admin_id):
    """Test attendance Excel with missing session."""
    
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=None)
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    with pytest.raises(HTTPException) as exc_info:
        await generate_attendance_excel(session_id, admin_id, mock_db)
    
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_generate_attendance_excel_not_owner(mock_db, session_id, admin_id, mock_session):
    """Test attendance Excel when admin is not owner."""
    
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=None)
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    with pytest.raises(HTTPException) as exc_info:
        await generate_attendance_excel(session_id, admin_id, mock_db)
    
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_generate_activity_report_excel_success(
    mock_db, activity_id, admin_id, mock_activity, mock_assignment, 
    mock_progress_update, mock_evidence, mock_review
):
    """Test successful activity report generation."""
    
    mock_activity.created_by = admin_id
    mock_assignment.activity_id = activity_id
    mock_assignment.progress_updates = [mock_progress_update]
    mock_assignment.reviews = [mock_review]
    mock_progress_update.evidence_items = [mock_evidence]
    
    mock_activity_result = AsyncMock()
    mock_activity_result.scalar_one_or_none = MagicMock(return_value=mock_activity)
    
    mock_assignments_result = AsyncMock()
    mock_assignments_result.unique = MagicMock(return_value=MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_assignment])))))
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            return mock_activity_result
        else:
            return mock_assignments_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    result = await generate_activity_report_excel(activity_id, admin_id, mock_db)
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0


@pytest.mark.asyncio
async def test_generate_activity_report_excel_not_found(mock_db, activity_id, admin_id):
    """Test activity report with missing activity."""
    
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=None)
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    with pytest.raises(HTTPException) as exc_info:
        await generate_activity_report_excel(activity_id, admin_id, mock_db)
    
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_generate_activity_report_excel_not_owner(mock_db, activity_id, admin_id):
    """Test activity report when not owner."""
    
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=None)
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    with pytest.raises(HTTPException) as exc_info:
        await generate_activity_report_excel(activity_id, admin_id, mock_db)
    
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_generate_activity_report_excel_multiple_assignments(
    mock_db, activity_id, admin_id, mock_activity, mock_assignment, 
    mock_progress_update, mock_evidence, mock_review
):
    """Test activity report with multiple assignments."""
    
    mock_activity.created_by = admin_id
    
    assignment2 = MagicMock()
    assignment2.id = uuid4()
    assignment2.member = MagicMock(full_name="Member 2", email="member2@test.com")
    assignment2.status = MagicMock(value="SUBMITTED")
    assignment2.created_at = "2026-09-08 08:00:00"
    assignment2.started_at = "2026-09-08 09:00:00"
    assignment2.submitted_at = "2026-09-08 14:00:00"
    assignment2.verified_at = None
    assignment2.progress_updates = [mock_progress_update]
    assignment2.reviews = []
    
    mock_assignment.progress_updates = [mock_progress_update]
    mock_assignment.reviews = [mock_review]
    mock_progress_update.evidence_items = [mock_evidence]
    
    mock_activity_result = AsyncMock()
    mock_activity_result.scalar_one_or_none = MagicMock(return_value=mock_activity)
    
    mock_assignments_result = AsyncMock()
    mock_assignments_result.unique = MagicMock(return_value=MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_assignment, assignment2])))))
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            return mock_activity_result
        else:
            return mock_assignments_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    result = await generate_activity_report_excel(activity_id, admin_id, mock_db)
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0


@pytest.mark.asyncio
async def test_generate_activities_bulk_excel_success(
    mock_db, admin_id, mock_activity, mock_assignment, 
    mock_progress_update, mock_evidence, mock_review
):
    """Test successful bulk activities report generation."""
    
    mock_activity.created_by = admin_id
    mock_assignment.activity_id = mock_activity.id
    mock_assignment.progress_updates = [mock_progress_update]
    mock_assignment.reviews = [mock_review]
    mock_progress_update.evidence_items = [mock_evidence]
    
    mock_activities_result = AsyncMock()
    mock_activities_result.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_activity])))
    
    mock_assignments_result = AsyncMock()
    mock_assignments_result.unique = MagicMock(return_value=MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_assignment])))))
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            return mock_activities_result
        else:
            return mock_assignments_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    result = await generate_activities_bulk_excel(admin_id, mock_db)
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0


@pytest.mark.asyncio
async def test_generate_activities_bulk_excel_no_activities(mock_db, admin_id):
    """Test bulk activities report with no activities."""
    
    mock_activities_result = AsyncMock()
    mock_activities_result.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[])))
    
    mock_db.execute = AsyncMock(return_value=mock_activities_result)
    result = await generate_activities_bulk_excel(admin_id, mock_db)
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0


@pytest.mark.asyncio
async def test_generate_activities_bulk_excel_with_event_filter(
    mock_db, admin_id, mock_activity, mock_assignment, mock_progress_update, mock_evidence
):
    """Test bulk activities with event filter."""
    
    event_id = uuid4()
    mock_activity.created_by = admin_id
    mock_activity.session_id = event_id
    mock_assignment.activity_id = mock_activity.id
    mock_assignment.progress_updates = [mock_progress_update]
    mock_assignment.reviews = []
    mock_progress_update.evidence_items = [mock_evidence]
    
    mock_activities_result = AsyncMock()
    mock_activities_result.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_activity])))
    
    mock_assignments_result = AsyncMock()
    mock_assignments_result.unique = MagicMock(return_value=MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_assignment])))))
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            return mock_activities_result
        else:
            return mock_assignments_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    result = await generate_activities_bulk_excel(admin_id, mock_db, event_id=event_id)
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0


@pytest.mark.asyncio
async def test_generate_activities_bulk_excel_with_category_filter(
    mock_db, admin_id, mock_activity, mock_assignment, mock_progress_update
):
    """Test bulk activities with category filter."""
    
    category = "LEARNING"
    mock_activity.created_by = admin_id
    mock_activity.category = category
    mock_assignment.activity_id = mock_activity.id
    mock_assignment.progress_updates = [mock_progress_update]
    mock_assignment.reviews = []
    mock_progress_update.evidence_items = []
    
    mock_activities_result = AsyncMock()
    mock_activities_result.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_activity])))
    
    mock_assignments_result = AsyncMock()
    mock_assignments_result.unique = MagicMock(return_value=MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_assignment])))))
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            return mock_activities_result
        else:
            return mock_assignments_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    result = await generate_activities_bulk_excel(admin_id, mock_db, category=category)
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0


@pytest.mark.asyncio
async def test_generate_activities_bulk_excel_with_priority_filter(
    mock_db, admin_id, mock_activity, mock_assignment, mock_progress_update
):
    """Test bulk activities with priority filter."""
    
    priority = "HIGH"
    mock_activity.created_by = admin_id
    mock_activity.priority = MagicMock(value=priority)
    mock_assignment.activity_id = mock_activity.id
    mock_assignment.progress_updates = [mock_progress_update]
    mock_assignment.reviews = []
    mock_progress_update.evidence_items = []
    
    mock_activities_result = AsyncMock()
    mock_activities_result.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_activity])))
    
    mock_assignments_result = AsyncMock()
    mock_assignments_result.unique = MagicMock(return_value=MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_assignment])))))
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            return mock_activities_result
        else:
            return mock_assignments_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    result = await generate_activities_bulk_excel(admin_id, mock_db, priority=priority)
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0


@pytest.mark.asyncio
async def test_generate_activities_bulk_excel_with_status_filter(
    mock_db, admin_id, mock_activity, mock_assignment, mock_progress_update
):
    """Test bulk activities with status filter."""
    
    status = "ACTIVE"
    mock_activity.created_by = admin_id
    mock_activity.status = MagicMock(value=status)
    mock_assignment.activity_id = mock_activity.id
    mock_assignment.progress_updates = [mock_progress_update]
    mock_assignment.reviews = []
    mock_progress_update.evidence_items = []
    
    mock_activities_result = AsyncMock()
    mock_activities_result.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_activity])))
    
    mock_assignments_result = AsyncMock()
    mock_assignments_result.unique = MagicMock(return_value=MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_assignment])))))
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            return mock_activities_result
        else:
            return mock_assignments_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    result = await generate_activities_bulk_excel(admin_id, mock_db, status=status)
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0


@pytest.mark.asyncio
async def test_generate_activities_bulk_excel_with_multiple_filters(
    mock_db, admin_id, mock_activity, mock_assignment, mock_progress_update
):
    """Test bulk activities with all filters applied."""
    
    event_id = uuid4()
    category = "LEARNING"
    priority = "HIGH"
    status = "ACTIVE"
    
    mock_activity.created_by = admin_id
    mock_activity.session_id = event_id
    mock_activity.category = category
    mock_activity.priority = MagicMock(value=priority)
    mock_activity.status = MagicMock(value=status)
    mock_assignment.activity_id = mock_activity.id
    mock_assignment.progress_updates = [mock_progress_update]
    mock_assignment.reviews = []
    mock_progress_update.evidence_items = []
    
    mock_activities_result = AsyncMock()
    mock_activities_result.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_activity])))
    
    mock_assignments_result = AsyncMock()
    mock_assignments_result.unique = MagicMock(return_value=MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_assignment])))))
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            return mock_activities_result
        else:
            return mock_assignments_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    result = await generate_activities_bulk_excel(
        admin_id, mock_db, 
        event_id=event_id, 
        category=category, 
        priority=priority, 
        status=status
    )
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0


@pytest.mark.asyncio
async def test_generate_activities_bulk_excel_invalid_priority(
    mock_db, admin_id, mock_activity, mock_assignment, mock_progress_update
):
    """Test bulk activities with invalid priority filter."""
    
    mock_activity.created_by = admin_id
    mock_assignment.activity_id = mock_activity.id
    mock_assignment.progress_updates = [mock_progress_update]
    mock_assignment.reviews = []
    mock_progress_update.evidence_items = []
    
    mock_activities_result = AsyncMock()
    mock_activities_result.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_activity])))
    
    mock_assignments_result = AsyncMock()
    mock_assignments_result.unique = MagicMock(return_value=MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_assignment])))))
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            return mock_activities_result
        else:
            return mock_assignments_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    result = await generate_activities_bulk_excel(admin_id, mock_db, priority="INVALID")
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0


@pytest.mark.asyncio
async def test_generate_activities_bulk_excel_invalid_status(
    mock_db, admin_id, mock_activity, mock_assignment, mock_progress_update
):
    """Test bulk activities with invalid status filter."""
    
    mock_activity.created_by = admin_id
    mock_assignment.activity_id = mock_activity.id
    mock_assignment.progress_updates = [mock_progress_update]
    mock_assignment.reviews = []
    mock_progress_update.evidence_items = []
    
    mock_activities_result = AsyncMock()
    mock_activities_result.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_activity])))
    
    mock_assignments_result = AsyncMock()
    mock_assignments_result.unique = MagicMock(return_value=MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_assignment])))))
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            return mock_activities_result
        else:
            return mock_assignments_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    result = await generate_activities_bulk_excel(admin_id, mock_db, status="INVALID")
    
    assert isinstance(result, BytesIO)
    assert result.getbuffer().nbytes > 0