"""Unit tests for app/services/attendance_service.py"""
import pytest
from uuid import uuid4
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch, mock_open
import sys
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, UploadFile
from app.services.attendance_service import (
    check_in, check_out, get_attendance_history, save_photo,
    validate_photo, save_attendance_photo_upload,
    validate_and_associate_photo_reference,
)
from app.models.session import SessionStatus
from app.models.attendance import AttendanceStatus

@pytest.fixture
def mock_db():
    return AsyncMock(spec=AsyncSession)

@pytest.fixture
def session_id():
    return uuid4()

@pytest.fixture
def member_id():
    return uuid4()

@pytest.fixture
def attendance_id():
    return uuid4()

@pytest.fixture
def device_id():
    return uuid4()

@pytest.fixture
def mock_session():
    session = MagicMock()
    session.id = uuid4()
    session.status = SessionStatus.OPEN
    session.start_time = datetime.now(timezone.utc)
    session.end_time = datetime.now(timezone.utc) + timedelta(hours=2)
    session.grace_period_minutes = 15
    session.boundary_type = MagicMock(value="GEOJSON")
    session.geojson = {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]}
    session.captured_points = None
    return session

@pytest.fixture
def mock_attendance():
    attendance = MagicMock()
    attendance.id = uuid4()
    attendance.session_id = uuid4()
    attendance.member_id = uuid4()
    attendance.check_in_time = datetime.now(timezone.utc)
    attendance.check_out_time = None
    attendance.checked_out = False
    attendance.latitude = 40.7128
    attendance.longitude = -74.0060
    attendance.gps_accuracy_meters = 5.0
    attendance.distance_meters = 10.0
    attendance.photo_path = "media/test_photo.jpg"
    attendance.final_status = AttendanceStatus.PRESENT
    attendance.flag_reason = None
    return attendance

@pytest.fixture
def mock_upload_file():
    file = MagicMock(spec=UploadFile)
    file.filename = "photo.jpg"
    file.content_type = "image/jpeg"
    file.read = AsyncMock(return_value=b"fake image data")
    file.seek = AsyncMock()
    return file

@pytest.fixture
def mock_upload_file_png():
    file = MagicMock(spec=UploadFile)
    file.filename = "photo.png"
    file.content_type = "image/png"
    file.read = AsyncMock(return_value=b"fake png data")
    file.seek = AsyncMock()
    return file

@pytest.mark.asyncio
async def test_check_in_no_photo_source(mock_db, session_id, member_id):
    """Test check-in with no photo source."""
    with pytest.raises(HTTPException) as exc_info:
        await check_in(session_id, member_id, 40.7128, -74.0060, 5.0, mock_db)
    assert exc_info.value.status_code == 422

@pytest.mark.asyncio
async def test_check_in_conflicting_photo_sources(mock_db, session_id, member_id, mock_upload_file):
    """Test check-in with both photo file and reference."""
    with pytest.raises(HTTPException) as exc_info:
        await check_in(session_id, member_id, 40.7128, -74.0060, 5.0, mock_db, photo_file=mock_upload_file, photo_reference="media/photo.jpg")
    assert exc_info.value.status_code == 422

@pytest.mark.asyncio
async def test_check_in_session_not_found(mock_db, session_id, member_id, mock_upload_file):
    """Test check-in when session not found."""
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=None)
    mock_db.execute = AsyncMock(return_value=mock_result)
    with pytest.raises(HTTPException) as exc_info:
        await check_in(session_id, member_id, 40.7128, -74.0060, 5.0, mock_db, photo_file=mock_upload_file)
    assert exc_info.value.status_code == 404

@pytest.mark.asyncio
async def test_check_in_duplicate(mock_db, session_id, member_id, mock_session, mock_upload_file):
    """Test check-in when member already checked in."""
    mock_session_result = AsyncMock()
    mock_session_result.scalar_one_or_none = MagicMock(return_value=mock_session)
    mock_dup_result = AsyncMock()
    mock_dup_result.scalar_one_or_none = MagicMock(return_value=MagicMock())
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        return mock_session_result if call_count[0] == 1 else mock_dup_result
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    with pytest.raises(HTTPException) as exc_info:
        await check_in(session_id, member_id, 40.7128, -74.0060, 5.0, mock_db, photo_file=mock_upload_file)
    assert exc_info.value.status_code == 409

@pytest.mark.asyncio
async def test_validate_photo_success_jpeg(mock_upload_file):
    """Test photo validation with valid JPEG."""
    await validate_photo(mock_upload_file)

@pytest.mark.asyncio
async def test_validate_photo_success_png(mock_upload_file_png):
    """Test photo validation with valid PNG."""
    await validate_photo(mock_upload_file_png)

@pytest.mark.asyncio
async def test_validate_photo_invalid_type():
    """Test photo validation with invalid type."""
    file = MagicMock(spec=UploadFile)
    file.content_type = "image/gif"
    file.read = AsyncMock(return_value=b"fake image")
    file.seek = AsyncMock()
    with pytest.raises(HTTPException) as exc_info:
        await validate_photo(file)
    assert exc_info.value.status_code == 422

@pytest.mark.asyncio
async def test_validate_photo_too_large():
    """Test photo validation with file too large."""
    large_data = b"x" * (6 * 1024 * 1024)
    file = MagicMock(spec=UploadFile)
    file.content_type = "image/jpeg"
    file.read = AsyncMock(return_value=large_data)
    file.seek = AsyncMock()
    with pytest.raises(HTTPException) as exc_info:
        await validate_photo(file)
    assert exc_info.value.status_code == 413

@pytest.mark.asyncio
async def test_save_photo_success(mock_upload_file, session_id, member_id):
    """Test successful photo save."""
    with patch('app.services.attendance_service.os.makedirs'):
        with patch('app.services.attendance_service.os.path.join', return_value="media/test.jpg"):
            with patch('builtins.open', mock_open()):
                with patch('app.services.attendance_service.validate_photo', new_callable=AsyncMock):
                    result = await save_photo(mock_upload_file, member_id, session_id)
    assert result == "media/test.jpg"

@pytest.mark.asyncio
async def test_get_attendance_history_success(mock_db, member_id, mock_attendance):
    """Test successful retrieval of attendance history."""
    mock_result = AsyncMock()
    mock_result.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[mock_attendance])))
    mock_db.execute = AsyncMock(return_value=mock_result)
    result = await get_attendance_history(member_id, mock_db)
    assert len(result) == 1

@pytest.mark.asyncio
async def test_get_attendance_history_empty(mock_db, member_id):
    """Test attendance history retrieval with no records."""
    mock_result = AsyncMock()
    mock_result.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[])))
    mock_db.execute = AsyncMock(return_value=mock_result)
    result = await get_attendance_history(member_id, mock_db)
    assert len(result) == 0

@pytest.mark.asyncio
async def test_check_out_not_found(mock_db, attendance_id, member_id):
    """Test check-out when attendance not found."""
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=None)
    mock_db.execute = AsyncMock(return_value=mock_result)
    with pytest.raises(HTTPException) as exc_info:
        await check_out(attendance_id, member_id, 40.7128, -74.0060, 5.0, None, mock_db)
    assert exc_info.value.status_code == 404

@pytest.mark.asyncio
async def test_check_out_unauthorized(mock_db, attendance_id, member_id, mock_attendance):
    """Test check-out with unauthorized member."""
    mock_attendance.member_id = uuid4()
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=mock_attendance)
    mock_db.execute = AsyncMock(return_value=mock_result)
    with pytest.raises(HTTPException) as exc_info:
        await check_out(attendance_id, member_id, 40.7128, -74.0060, 5.0, None, mock_db)
    assert exc_info.value.status_code == 403

@pytest.mark.asyncio
async def test_check_out_already_checked_out(mock_db, attendance_id, member_id, mock_attendance):
    """Test check-out when already checked out."""
    mock_attendance.checked_out = True
    mock_attendance.member_id = member_id
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=mock_attendance)
    mock_db.execute = AsyncMock(return_value=mock_result)
    with pytest.raises(HTTPException) as exc_info:
        await check_out(attendance_id, member_id, 40.7128, -74.0060, 5.0, None, mock_db)
    assert exc_info.value.status_code == 409

# Additional tests for success paths - simplified without service module patching

@pytest.mark.asyncio
async def test_save_attendance_photo_upload_success(mock_db, mock_upload_file, member_id, device_id):
    """Test successful attendance photo upload."""
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    with patch('app.services.attendance_service.validate_photo', new_callable=AsyncMock):
        with patch('app.services.attendance_service.os.makedirs'):
            with patch('app.services.attendance_service.os.path.join') as mock_join:
                mock_join.return_value = "media/attendance/2026/01/01/test.jpg"
                with patch('builtins.open', mock_open()):
                    photo_ref, upload_id = await save_attendance_photo_upload(mock_upload_file, member_id, device_id, mock_db)
    
    assert photo_ref is not None
    assert upload_id is not None


@pytest.mark.asyncio
async def test_check_out_success_with_duration(mock_db, attendance_id, member_id, mock_attendance):
    """Test successful check-out with duration calculation."""
    from app.services import duration_service as orig_duration
    from app.services import presence_service as orig_presence
    
    mock_attendance.checked_out = False
    mock_attendance.member_id = member_id
    mock_attendance.check_in_time = datetime.now(timezone.utc)
    
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=mock_attendance)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    with patch.object(orig_duration, 'calculate_outside_duration', new_callable=AsyncMock, return_value=10):
        with patch.object(orig_duration, 'calculate_attendance_duration', return_value=(480, 470)):
            with patch.object(orig_presence, 'record_presence_event', new_callable=AsyncMock):
                result = await check_out(attendance_id, member_id, 40.7128, -74.0060, 5.0, None, mock_db)
    
    assert result.checked_out is True
    assert result.attendance_duration_minutes == 480
    assert result.outside_duration_minutes == 10


@pytest.mark.asyncio
async def test_check_out_with_client_timestamp(mock_db, attendance_id, member_id, mock_attendance):
    """Test check-out with client device timestamp."""
    from app.services import duration_service as orig_duration
    from app.services import presence_service as orig_presence
    
    mock_attendance.checked_out = False
    mock_attendance.member_id = member_id
    mock_attendance.check_in_time = datetime.now(timezone.utc)
    
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=mock_attendance)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    client_time = datetime.now(timezone.utc)
    
    with patch.object(orig_duration, 'calculate_outside_duration', new_callable=AsyncMock, return_value=5):
        with patch.object(orig_duration, 'calculate_attendance_duration', return_value=(500, 495)):
            with patch.object(orig_presence, 'record_presence_event', new_callable=AsyncMock):
                result = await check_out(attendance_id, member_id, 40.7128, -74.0060, 5.0, client_time, mock_db)
    
    assert result.checked_out is True

# Tests for uncovered branches (check_in success paths)

@pytest.mark.asyncio
async def test_check_in_success_geojson_inside_present(mock_db, session_id, member_id, mock_session, mock_upload_file):
    """Test successful check-in with GEOJSON boundary, inside, and PRESENT status."""
    mock_session.boundary_type.value = "GEOJSON"
    mock_session.grace_period_minutes = 15
    mock_session.start_time = datetime.now(timezone.utc) - timedelta(minutes=5)
    
    mock_session_result = AsyncMock()
    mock_session_result.scalar_one_or_none = MagicMock(return_value=mock_session)
    mock_dup_result = AsyncMock()
    mock_dup_result.scalar_one_or_none = MagicMock(return_value=None)
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        return mock_session_result if call_count[0] == 1 else mock_dup_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    mock_db.flush = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    with patch('app.services.attendance_service.boundary_service') as mock_boundary:
        mock_boundary.point_in_geojson = MagicMock(return_value=True)
        mock_boundary.calculate_distance_to_boundary = MagicMock(return_value=5.0)
        with patch('app.services.attendance_service.save_photo', new_callable=AsyncMock, return_value="media/photo.jpg"):
            result = await check_in(session_id, member_id, 40.7128, -74.0060, 5.0, mock_db, photo_file=mock_upload_file)
    
    assert result.final_status == AttendanceStatus.PRESENT
    assert result.flag_reason is None


@pytest.mark.asyncio
async def test_check_in_success_geojson_inside_late(mock_db, session_id, member_id, mock_session, mock_upload_file):
    """Test successful check-in with GEOJSON boundary, inside, and LATE status."""
    mock_session.boundary_type.value = "GEOJSON"
    mock_session.grace_period_minutes = 15
    mock_session.start_time = datetime.now(timezone.utc) - timedelta(minutes=30)
    
    mock_session_result = AsyncMock()
    mock_session_result.scalar_one_or_none = MagicMock(return_value=mock_session)
    mock_dup_result = AsyncMock()
    mock_dup_result.scalar_one_or_none = MagicMock(return_value=None)
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        return mock_session_result if call_count[0] == 1 else mock_dup_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    mock_db.flush = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    with patch('app.services.attendance_service.boundary_service') as mock_boundary:
        mock_boundary.point_in_geojson = MagicMock(return_value=True)
        mock_boundary.calculate_distance_to_boundary = MagicMock(return_value=5.0)
        with patch('app.services.attendance_service.save_photo', new_callable=AsyncMock, return_value="media/photo.jpg"):
            result = await check_in(session_id, member_id, 40.7128, -74.0060, 5.0, mock_db, photo_file=mock_upload_file)
    
    assert result.final_status == AttendanceStatus.LATE



@pytest.mark.asyncio
async def test_check_in_success_geojson_inside_late(mock_db, session_id, member_id, mock_session, mock_upload_file):
    """Test successful check-in with GEOJSON boundary, inside, and LATE status."""
    mock_session.boundary_type.value = "GEOJSON"
    mock_session.grace_period_minutes = 15
    mock_session.start_time = datetime.now(timezone.utc) - timedelta(minutes=30)
    
    mock_session_result = AsyncMock()
    mock_session_result.scalar_one_or_none = MagicMock(return_value=mock_session)
    mock_dup_result = AsyncMock()
    mock_dup_result.scalar_one_or_none = MagicMock(return_value=None)
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        return mock_session_result if call_count[0] == 1 else mock_dup_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    mock_db.flush = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    with patch('app.services.attendance_service.boundary_service') as mock_boundary:
        mock_boundary.point_in_geojson = MagicMock(return_value=True)
        mock_boundary.calculate_distance_to_boundary = MagicMock(return_value=5.0)
        with patch('app.services.attendance_service.save_photo', new_callable=AsyncMock, return_value="media/photo.jpg"):
            result = await check_in(session_id, member_id, 40.7128, -74.0060, 5.0, mock_db, photo_file=mock_upload_file)
    
    assert result.final_status == AttendanceStatus.LATE


@pytest.mark.asyncio
async def test_check_in_outside_boundary_pending_verification(mock_db, session_id, member_id, mock_session, mock_upload_file):
    """Test check-in outside boundary with high GPS accuracy sets PENDING_VERIFICATION."""
    mock_session.boundary_type.value = "GEOJSON"
    
    mock_session_result = AsyncMock()
    mock_session_result.scalar_one_or_none = MagicMock(return_value=mock_session)
    mock_dup_result = AsyncMock()
    mock_dup_result.scalar_one_or_none = MagicMock(return_value=None)
    
    call_count = [0]
    def execute_side_effect(*args, **kwargs):
        call_count[0] += 1
        return mock_session_result if call_count[0] == 1 else mock_dup_result
    
    mock_db.execute = AsyncMock(side_effect=execute_side_effect)
    mock_db.flush = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    with patch('app.services.attendance_service.boundary_service') as mock_boundary:
        mock_boundary.point_in_geojson = MagicMock(return_value=False)
        mock_boundary.calculate_distance_to_boundary = MagicMock(return_value=50.0)
        with patch('app.services.attendance_service.save_photo', new_callable=AsyncMock, return_value="media/photo.jpg"):
            result = await check_in(session_id, member_id, 40.7128, -74.0060, 35.0, mock_db, photo_file=mock_upload_file)
    
    assert result.final_status == AttendanceStatus.PENDING_VERIFICATION
    assert result.flag_reason == "GPS_ACCURACY_TOO_LOW"




# Additional tests for photo reference paths

@pytest.mark.asyncio
async def test_validate_photo_ref_success(mock_db, member_id):
    """Test photo reference validation succeeds."""
    photo_ref = "media/attendance/2026/01/01/photo.jpg"
    
    mock_upload = MagicMock()
    mock_upload.member_id = member_id
    mock_upload.associated_checkin_id = None
    
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=mock_upload)
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    with patch('app.services.attendance_service.os.path.normpath', return_value=photo_ref):
        with patch('app.services.attendance_service.os.path.abspath', return_value=f"/app/{photo_ref}"):
            with patch('app.services.attendance_service.os.path.exists', return_value=True):
                with patch("builtins.open", mock_open()):
                    result = await validate_and_associate_photo_reference(photo_ref, member_id, mock_db)
    
    assert result == photo_ref


@pytest.mark.asyncio
async def test_validate_photo_ref_path_traversal(mock_db, member_id):
    """Test photo reference blocks path traversal."""
    photo_ref = "media/attendance/../../../etc/passwd"
    
    mock_db.execute = AsyncMock()
    
    with patch('app.services.attendance_service.os.path.normpath', return_value="etc/passwd"):
        with pytest.raises(HTTPException) as exc_info:
            await validate_and_associate_photo_reference(photo_ref, member_id, mock_db)
    
    assert exc_info.value.status_code == 422
