"""Comprehensive unit tests for evidence_service.py - Tests all service functions."""

import pytest
from io import BytesIO
from uuid import uuid4
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch, mock_open
from fastapi import HTTPException, UploadFile, status

from app.services import evidence_service
from app.models.evidence import Evidence, EvidenceType
from app.models.progress_update import ProgressUpdate
from app.models.activity_assignment import ActivityAssignment, AssignmentStatus


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def mock_upload_file_photo():
    """Create a mock UploadFile for photo."""
    file = AsyncMock(spec=UploadFile)
    file.content_type = "image/jpeg"
    file.filename = "test_photo.jpg"
    file.read = AsyncMock(return_value=b"fake photo content")
    return file


@pytest.fixture
def mock_upload_file_video():
    """Create a mock UploadFile for video."""
    file = AsyncMock(spec=UploadFile)
    file.content_type = "video/mp4"
    file.filename = "test_video.mp4"
    file.read = AsyncMock(return_value=b"fake video content" * 1000)  # ~19KB
    return file


@pytest.fixture
def mock_upload_file_invalid_type():
    """Create a mock UploadFile with invalid type."""
    file = AsyncMock(spec=UploadFile)
    file.content_type = "application/pdf"
    file.filename = "test.pdf"
    file.read = AsyncMock(return_value=b"fake pdf content")
    return file


@pytest.fixture
def mock_upload_file_too_large():
    """Create a mock UploadFile that's too large."""
    file = AsyncMock(spec=UploadFile)
    file.content_type = "image/jpeg"
    file.filename = "large_photo.jpg"
    # 10MB of data
    file.read = AsyncMock(return_value=b"x" * (10 * 1024 * 1024 + 1))
    return file


@pytest.fixture
def test_assignment_id():
    """Generate a test assignment ID."""
    return uuid4()


@pytest.fixture
def test_member_id():
    """Generate a test member ID."""
    return uuid4()


@pytest.fixture
def test_progress_update_id():
    """Generate a test progress update ID."""
    return uuid4()


# ============================================================================
# UPLOAD_PHOTOS Tests
# ============================================================================

@pytest.mark.asyncio
async def test_upload_photos_success(test_db, test_assignment_id, test_member_id, mock_upload_file_photo):
    """Test: Photos uploaded successfully with all metadata saved."""
    # Mock the database operations
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    progress_update = MagicMock(spec=ProgressUpdate)
    progress_update.id = uuid4()
    progress_update.assignment_id = test_assignment_id
    
    with patch('app.services.evidence_service._validate_assignment', return_value=assignment), \
         patch('app.services.evidence_service._get_or_create_progress_update', return_value=progress_update), \
         patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute, \
         patch('pathlib.Path.mkdir'), \
         patch('builtins.open', mock_open()), \
         patch('app.services.evidence_service.EVIDENCE_STORAGE_DIR', Path('/fake/storage')):
        
        # Mock database query for existing photos
        query_result = MagicMock()
        query_result.scalars.return_value.all.return_value = []
        mock_execute.return_value = query_result
        
        # Mock db.add and db.commit
        test_db.add = MagicMock()
        test_db.commit = AsyncMock()
        
        result = await evidence_service.upload_photos(
            test_assignment_id,
            [mock_upload_file_photo],
            test_member_id,
            test_db
        )
        
        assert result == 1
        assert test_db.add.called


@pytest.mark.asyncio
async def test_upload_photos_assignment_not_found(test_db, test_assignment_id, test_member_id, mock_upload_file_photo):
    """Test: 404 when assignment doesn't exist."""
    with patch('app.services.evidence_service._validate_assignment') as mock_validate:
        mock_validate.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ASSIGNMENT_NOT_FOUND", "message": "Assignment not found"}
        )
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service.upload_photos(
                test_assignment_id,
                [mock_upload_file_photo],
                test_member_id,
                test_db
            )
        
        assert exc_info.value.status_code == 404
        assert exc_info.value.detail["code"] == "ASSIGNMENT_NOT_FOUND"


@pytest.mark.asyncio
async def test_upload_photos_unauthorized(test_db, test_assignment_id, test_member_id, mock_upload_file_photo):
    """Test: 403 when member doesn't own assignment."""
    with patch('app.services.evidence_service._validate_assignment') as mock_validate:
        mock_validate.side_effect = HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "NOT_AUTHORIZED", "message": "You can only upload evidence for your own assignments"}
        )
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service.upload_photos(
                test_assignment_id,
                [mock_upload_file_photo],
                uuid4(),  # Different member ID
                test_db
            )
        
        assert exc_info.value.status_code == 403
        assert exc_info.value.detail["code"] == "NOT_AUTHORIZED"


@pytest.mark.asyncio
async def test_upload_photos_invalid_status(test_db, test_assignment_id, test_member_id, mock_upload_file_photo):
    """Test: 409 when assignment is not IN_PROGRESS or NEEDS_CHANGES."""
    with patch('app.services.evidence_service._validate_assignment') as mock_validate:
        mock_validate.side_effect = HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "INVALID_STATUS",
                "message": f"Evidence can only be uploaded for IN_PROGRESS or NEEDS_CHANGES assignments. Current: VERIFIED"
            }
        )
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service.upload_photos(
                test_assignment_id,
                [mock_upload_file_photo],
                test_member_id,
                test_db
            )
        
        assert exc_info.value.status_code == 409
        assert exc_info.value.detail["code"] == "INVALID_STATUS"


@pytest.mark.asyncio
async def test_upload_photos_limit_exceeded(test_db, test_assignment_id, test_member_id, mock_upload_file_photo):
    """Test: 422 when photo count exceeds MAX_PHOTOS_PER_ASSIGNMENT."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    progress_update = MagicMock(spec=ProgressUpdate)
    progress_update.id = uuid4()
    
    # Mock 10 existing photos
    existing_photos = [MagicMock(spec=Evidence) for _ in range(10)]
    
    with patch('app.services.evidence_service._validate_assignment', return_value=assignment), \
         patch('app.services.evidence_service._get_or_create_progress_update', return_value=progress_update), \
         patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        
        query_result = MagicMock()
        query_result.scalars.return_value.all.return_value = existing_photos
        mock_execute.return_value = query_result
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service.upload_photos(
                test_assignment_id,
                [mock_upload_file_photo],
                test_member_id,
                test_db
            )
        
        assert exc_info.value.status_code == 422
        assert exc_info.value.detail["code"] == "PHOTO_LIMIT_EXCEEDED"


@pytest.mark.asyncio
async def test_upload_photos_unsupported_type(test_db, test_assignment_id, test_member_id, mock_upload_file_invalid_type):
    """Test: 415 when photo type is not allowed."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    progress_update = MagicMock(spec=ProgressUpdate)
    progress_update.id = uuid4()
    
    with patch('app.services.evidence_service._validate_assignment', return_value=assignment), \
         patch('app.services.evidence_service._get_or_create_progress_update', return_value=progress_update), \
         patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        
        query_result = MagicMock()
        query_result.scalars.return_value.all.return_value = []
        mock_execute.return_value = query_result
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service.upload_photos(
                test_assignment_id,
                [mock_upload_file_invalid_type],
                test_member_id,
                test_db
            )
        
        assert exc_info.value.status_code == 415
        assert exc_info.value.detail["code"] == "UNSUPPORTED_FILE_TYPE"


@pytest.mark.asyncio
async def test_upload_photos_file_too_large(test_db, test_assignment_id, test_member_id, mock_upload_file_too_large):
    """Test: 413 when photo exceeds MAX_PHOTO_SIZE_MB."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    progress_update = MagicMock(spec=ProgressUpdate)
    progress_update.id = uuid4()
    
    with patch('app.services.evidence_service._validate_assignment', return_value=assignment), \
         patch('app.services.evidence_service._get_or_create_progress_update', return_value=progress_update), \
         patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        
        query_result = MagicMock()
        query_result.scalars.return_value.all.return_value = []
        mock_execute.return_value = query_result
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service.upload_photos(
                test_assignment_id,
                [mock_upload_file_too_large],
                test_member_id,
                test_db
            )
        
        assert exc_info.value.status_code == 413
        assert exc_info.value.detail["code"] == "FILE_TOO_LARGE"


@pytest.mark.asyncio
async def test_upload_photos_multiple_success(test_db, test_assignment_id, test_member_id):
    """Test: Multiple photos uploaded successfully."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    progress_update = MagicMock(spec=ProgressUpdate)
    progress_update.id = uuid4()
    
    # Create 3 valid photo files
    photos = []
    for i in range(3):
        file = AsyncMock(spec=UploadFile)
        file.content_type = "image/jpeg"
        file.filename = f"photo_{i}.jpg"
        file.read = AsyncMock(return_value=b"fake photo content")
        photos.append(file)
    
    with patch('app.services.evidence_service._validate_assignment', return_value=assignment), \
         patch('app.services.evidence_service._get_or_create_progress_update', return_value=progress_update), \
         patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute, \
         patch('pathlib.Path.mkdir'), \
         patch('builtins.open', mock_open()), \
         patch('app.services.evidence_service.EVIDENCE_STORAGE_DIR', Path('/fake/storage')):
        
        query_result = MagicMock()
        query_result.scalars.return_value.all.return_value = []
        mock_execute.return_value = query_result
        
        test_db.add = MagicMock()
        test_db.commit = AsyncMock()
        
        result = await evidence_service.upload_photos(
            test_assignment_id,
            photos,
            test_member_id,
            test_db
        )
        
        assert result == 3
        assert test_db.add.call_count >= 3


# ============================================================================
# UPLOAD_VIDEOS Tests
# ============================================================================

@pytest.mark.asyncio
async def test_upload_videos_success(test_db, test_assignment_id, test_member_id, mock_upload_file_video):
    """Test: Videos uploaded successfully with all metadata saved."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    progress_update = MagicMock(spec=ProgressUpdate)
    progress_update.id = uuid4()
    progress_update.assignment_id = test_assignment_id
    
    with patch('app.services.evidence_service._validate_assignment', return_value=assignment), \
         patch('app.services.evidence_service._get_or_create_progress_update', return_value=progress_update), \
         patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute, \
         patch('pathlib.Path.mkdir'), \
         patch('builtins.open', mock_open()), \
         patch('app.services.evidence_service.EVIDENCE_STORAGE_DIR', Path('/fake/storage')):
        
        query_result = MagicMock()
        query_result.scalars.return_value.all.return_value = []
        mock_execute.return_value = query_result
        
        test_db.add = MagicMock()
        test_db.commit = AsyncMock()
        
        result = await evidence_service.upload_videos(
            test_assignment_id,
            [mock_upload_file_video],
            test_member_id,
            test_db
        )
        
        assert result == 1
        assert test_db.add.called


@pytest.mark.asyncio
async def test_upload_videos_assignment_not_found(test_db, test_assignment_id, test_member_id, mock_upload_file_video):
    """Test: 404 when assignment doesn't exist."""
    with patch('app.services.evidence_service._validate_assignment') as mock_validate:
        mock_validate.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ASSIGNMENT_NOT_FOUND", "message": "Assignment not found"}
        )
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service.upload_videos(
                test_assignment_id,
                [mock_upload_file_video],
                test_member_id,
                test_db
            )
        
        assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_upload_videos_unauthorized(test_db, test_assignment_id, test_member_id, mock_upload_file_video):
    """Test: 403 when member doesn't own assignment."""
    with patch('app.services.evidence_service._validate_assignment') as mock_validate:
        mock_validate.side_effect = HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "NOT_AUTHORIZED", "message": "You can only upload evidence for your own assignments"}
        )
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service.upload_videos(
                test_assignment_id,
                [mock_upload_file_video],
                uuid4(),
                test_db
            )
        
        assert exc_info.value.status_code == 403


@pytest.mark.asyncio
async def test_upload_videos_invalid_status(test_db, test_assignment_id, test_member_id, mock_upload_file_video):
    """Test: 409 when assignment is not IN_PROGRESS or NEEDS_CHANGES."""
    with patch('app.services.evidence_service._validate_assignment') as mock_validate:
        mock_validate.side_effect = HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "INVALID_STATUS",
                "message": "Evidence can only be uploaded for IN_PROGRESS or NEEDS_CHANGES assignments. Current: VERIFIED"
            }
        )
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service.upload_videos(
                test_assignment_id,
                [mock_upload_file_video],
                test_member_id,
                test_db
            )
        
        assert exc_info.value.status_code == 409


@pytest.mark.asyncio
async def test_upload_videos_limit_exceeded(test_db, test_assignment_id, test_member_id, mock_upload_file_video):
    """Test: 422 when video count exceeds MAX_VIDEOS_PER_ASSIGNMENT."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    progress_update = MagicMock(spec=ProgressUpdate)
    progress_update.id = uuid4()
    
    # Mock 2 existing videos
    existing_videos = [MagicMock(spec=Evidence) for _ in range(2)]
    
    with patch('app.services.evidence_service._validate_assignment', return_value=assignment), \
         patch('app.services.evidence_service._get_or_create_progress_update', return_value=progress_update), \
         patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        
        query_result = MagicMock()
        query_result.scalars.return_value.all.return_value = existing_videos
        mock_execute.return_value = query_result
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service.upload_videos(
                test_assignment_id,
                [mock_upload_file_video],
                test_member_id,
                test_db
            )
        
        assert exc_info.value.status_code == 422
        assert exc_info.value.detail["code"] == "VIDEO_LIMIT_EXCEEDED"


@pytest.mark.asyncio
async def test_upload_videos_unsupported_type(test_db, test_assignment_id, test_member_id, mock_upload_file_invalid_type):
    """Test: 415 when video type is not allowed."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    progress_update = MagicMock(spec=ProgressUpdate)
    progress_update.id = uuid4()
    
    with patch('app.services.evidence_service._validate_assignment', return_value=assignment), \
         patch('app.services.evidence_service._get_or_create_progress_update', return_value=progress_update), \
         patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        
        query_result = MagicMock()
        query_result.scalars.return_value.all.return_value = []
        mock_execute.return_value = query_result
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service.upload_videos(
                test_assignment_id,
                [mock_upload_file_invalid_type],
                test_member_id,
                test_db
            )
        
        assert exc_info.value.status_code == 415


@pytest.mark.asyncio
async def test_upload_videos_file_too_large(test_db, test_assignment_id, test_member_id):
    """Test: 413 when video exceeds MAX_VIDEO_SIZE_MB."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    progress_update = MagicMock(spec=ProgressUpdate)
    progress_update.id = uuid4()
    
    # Create a file that's > 100MB
    large_video = AsyncMock(spec=UploadFile)
    large_video.content_type = "video/mp4"
    large_video.filename = "large_video.mp4"
    large_video.read = AsyncMock(return_value=b"x" * (101 * 1024 * 1024))
    
    with patch('app.services.evidence_service._validate_assignment', return_value=assignment), \
         patch('app.services.evidence_service._get_or_create_progress_update', return_value=progress_update), \
         patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        
        query_result = MagicMock()
        query_result.scalars.return_value.all.return_value = []
        mock_execute.return_value = query_result
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service.upload_videos(
                test_assignment_id,
                [large_video],
                test_member_id,
                test_db
            )
        
        assert exc_info.value.status_code == 413


@pytest.mark.asyncio
async def test_upload_videos_multiple_success(test_db, test_assignment_id, test_member_id):
    """Test: Multiple videos uploaded successfully."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    progress_update = MagicMock(spec=ProgressUpdate)
    progress_update.id = uuid4()
    
    # Create 2 valid video files
    videos = []
    for i in range(2):
        file = AsyncMock(spec=UploadFile)
        file.content_type = "video/mp4"
        file.filename = f"video_{i}.mp4"
        file.read = AsyncMock(return_value=b"fake video content" * 500)
        videos.append(file)
    
    with patch('app.services.evidence_service._validate_assignment', return_value=assignment), \
         patch('app.services.evidence_service._get_or_create_progress_update', return_value=progress_update), \
         patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute, \
         patch('pathlib.Path.mkdir'), \
         patch('builtins.open', mock_open()), \
         patch('app.services.evidence_service.EVIDENCE_STORAGE_DIR', Path('/fake/storage')):
        
        query_result = MagicMock()
        query_result.scalars.return_value.all.return_value = []
        mock_execute.return_value = query_result
        
        test_db.add = MagicMock()
        test_db.commit = AsyncMock()
        
        result = await evidence_service.upload_videos(
            test_assignment_id,
            videos,
            test_member_id,
            test_db
        )
        
        assert result == 2


# ============================================================================
# _VALIDATE_ASSIGNMENT Tests
# ============================================================================

@pytest.mark.asyncio
async def test_validate_assignment_success(test_db, test_assignment_id, test_member_id):
    """Test: Assignment validated successfully."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    with patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        query_result = MagicMock()
        query_result.scalar_one_or_none.return_value = assignment
        mock_execute.return_value = query_result
        
        result = await evidence_service._validate_assignment(test_assignment_id, test_member_id, test_db)
        
        assert result == assignment


@pytest.mark.asyncio
async def test_validate_assignment_not_found(test_db, test_assignment_id, test_member_id):
    """Test: 404 when assignment doesn't exist."""
    with patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        query_result = MagicMock()
        query_result.scalar_one_or_none.return_value = None
        mock_execute.return_value = query_result
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service._validate_assignment(test_assignment_id, test_member_id, test_db)
        
        assert exc_info.value.status_code == 404
        assert exc_info.value.detail["code"] == "ASSIGNMENT_NOT_FOUND"


@pytest.mark.asyncio
async def test_validate_assignment_unauthorized(test_db, test_assignment_id, test_member_id):
    """Test: 403 when user doesn't own assignment."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = uuid4()  # Different user
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    with patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        query_result = MagicMock()
        query_result.scalar_one_or_none.return_value = assignment
        mock_execute.return_value = query_result
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service._validate_assignment(test_assignment_id, test_member_id, test_db)
        
        assert exc_info.value.status_code == 403
        assert exc_info.value.detail["code"] == "NOT_AUTHORIZED"


@pytest.mark.asyncio
async def test_validate_assignment_invalid_status(test_db, test_assignment_id, test_member_id):
    """Test: 409 when assignment is in invalid status."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.VERIFIED
    
    with patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        query_result = MagicMock()
        query_result.scalar_one_or_none.return_value = assignment
        mock_execute.return_value = query_result
        
        with pytest.raises(HTTPException) as exc_info:
            await evidence_service._validate_assignment(test_assignment_id, test_member_id, test_db)
        
        assert exc_info.value.status_code == 409
        assert exc_info.value.detail["code"] == "INVALID_STATUS"


@pytest.mark.asyncio
async def test_validate_assignment_needs_changes_status(test_db, test_assignment_id, test_member_id):
    """Test: Assignment with NEEDS_CHANGES status is valid."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.NEEDS_CHANGES
    
    with patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        query_result = MagicMock()
        query_result.scalar_one_or_none.return_value = assignment
        mock_execute.return_value = query_result
        
        result = await evidence_service._validate_assignment(test_assignment_id, test_member_id, test_db)
        
        assert result == assignment


# ============================================================================
# _GET_OR_CREATE_PROGRESS_UPDATE Tests
# ============================================================================

@pytest.mark.asyncio
async def test_get_or_create_progress_update_get_existing(test_db, test_assignment_id):
    """Test: Existing progress update is retrieved."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    
    progress_update = MagicMock(spec=ProgressUpdate)
    progress_update.id = uuid4()
    progress_update.assignment_id = test_assignment_id
    progress_update.created_at = datetime.now(timezone.utc)
    
    with patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        query_result = MagicMock()
        query_result.scalar_one_or_none.return_value = progress_update
        mock_execute.return_value = query_result
        
        result = await evidence_service._get_or_create_progress_update(assignment, test_db)
        
        assert result == progress_update


@pytest.mark.asyncio
async def test_get_or_create_progress_update_create_new(test_db, test_assignment_id):
    """Test: New progress update is created when none exists."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    
    with patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        query_result = MagicMock()
        query_result.scalar_one_or_none.return_value = None
        mock_execute.return_value = query_result
        
        test_db.add = MagicMock()
        test_db.commit = AsyncMock()
        test_db.refresh = AsyncMock()
        
        result = await evidence_service._get_or_create_progress_update(assignment, test_db)
        
        assert result is not None
        assert result.assignment_id == test_assignment_id
        assert result.title == "Evidence Upload"
        assert test_db.add.called
        assert test_db.commit.called
        assert test_db.refresh.called


@pytest.mark.asyncio
async def test_get_or_create_progress_update_returns_most_recent(test_db, test_assignment_id):
    """Test: Most recent progress update is returned when multiple exist."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    
    progress_update_old = MagicMock(spec=ProgressUpdate)
    progress_update_old.id = uuid4()
    progress_update_old.created_at = datetime.now(timezone.utc)
    
    progress_update_new = MagicMock(spec=ProgressUpdate)
    progress_update_new.id = uuid4()
    progress_update_new.created_at = datetime.now(timezone.utc)
    
    with patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute:
        # Returns the newer one (order by desc was applied)
        query_result = MagicMock()
        query_result.scalar_one_or_none.return_value = progress_update_new
        mock_execute.return_value = query_result
        
        result = await evidence_service._get_or_create_progress_update(assignment, test_db)
        
        assert result == progress_update_new


# ============================================================================
# Integration-like tests
# ============================================================================

@pytest.mark.asyncio
async def test_upload_photos_with_valid_png(test_db, test_assignment_id, test_member_id):
    """Test: PNG photos are accepted."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    progress_update = MagicMock(spec=ProgressUpdate)
    progress_update.id = uuid4()
    
    png_file = AsyncMock(spec=UploadFile)
    png_file.content_type = "image/png"
    png_file.filename = "test.png"
    png_file.read = AsyncMock(return_value=b"fake png content")
    
    with patch('app.services.evidence_service._validate_assignment', return_value=assignment), \
         patch('app.services.evidence_service._get_or_create_progress_update', return_value=progress_update), \
         patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute, \
         patch('pathlib.Path.mkdir'), \
         patch('builtins.open', mock_open()), \
         patch('app.services.evidence_service.EVIDENCE_STORAGE_DIR', Path('/fake/storage')):
        
        query_result = MagicMock()
        query_result.scalars.return_value.all.return_value = []
        mock_execute.return_value = query_result
        
        test_db.add = MagicMock()
        test_db.commit = AsyncMock()
        
        result = await evidence_service.upload_photos(
            test_assignment_id,
            [png_file],
            test_member_id,
            test_db
        )
        
        assert result == 1


@pytest.mark.asyncio
async def test_upload_videos_with_valid_webm(test_db, test_assignment_id, test_member_id):
    """Test: WebM videos are accepted."""
    assignment = MagicMock(spec=ActivityAssignment)
    assignment.id = test_assignment_id
    assignment.user_id = test_member_id
    assignment.status = AssignmentStatus.IN_PROGRESS
    
    progress_update = MagicMock(spec=ProgressUpdate)
    progress_update.id = uuid4()
    
    webm_file = AsyncMock(spec=UploadFile)
    webm_file.content_type = "video/webm"
    webm_file.filename = "test.webm"
    webm_file.read = AsyncMock(return_value=b"fake webm content" * 500)
    
    with patch('app.services.evidence_service._validate_assignment', return_value=assignment), \
         patch('app.services.evidence_service._get_or_create_progress_update', return_value=progress_update), \
         patch('sqlalchemy.ext.asyncio.AsyncSession.execute') as mock_execute, \
         patch('pathlib.Path.mkdir'), \
         patch('builtins.open', mock_open()), \
         patch('app.services.evidence_service.EVIDENCE_STORAGE_DIR', Path('/fake/storage')):
        
        query_result = MagicMock()
        query_result.scalars.return_value.all.return_value = []
        mock_execute.return_value = query_result
        
        test_db.add = MagicMock()
        test_db.commit = AsyncMock()
        
        result = await evidence_service.upload_videos(
            test_assignment_id,
            [webm_file],
            test_member_id,
            test_db
        )
        
        assert result == 1
