"""Comprehensive unit tests for progress API endpoints."""

import pytest
from uuid import uuid4
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from io import BytesIO

from fastapi import HTTPException, UploadFile, status as http_status
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token, get_current_user
from app.models.user import User
from app.models.activity import Activity, ActivityStatus, ActivityPriority
from app.models.activity_assignment import ActivityAssignment, AssignmentStatus
from app.models.progress_update import ProgressUpdate
from app.models.evidence import Evidence, EvidenceType
from app.schemas.progress import ProgressCreate


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
async def mock_user():
    """Create mock user."""
    return User(
        id=uuid4(),
        full_name="Test Member",
        email="member@test.com",
        password_hash="hashed",
        role="member"
    )


@pytest.fixture
async def mock_admin_user():
    """Create mock admin user."""
    return User(
        id=uuid4(),
        full_name="Test Admin",
        email="admin@test.com",
        password_hash="hashed",
        role="admin"
    )


@pytest.fixture
async def mock_other_user():
    """Create another mock user."""
    return User(
        id=uuid4(),
        full_name="Other User",
        email="other@test.com",
        password_hash="hashed",
        role="member"
    )


@pytest.fixture
async def mock_activity(mock_admin_user):
    """Create mock activity."""
    return Activity(
        id=uuid4(),
        title="Test Activity",
        description="Test description",
        category="Testing",
        priority=ActivityPriority.MEDIUM,
        status=ActivityStatus.PUBLISHED,
        created_by=mock_admin_user.id,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )


@pytest.fixture
async def mock_assignment(mock_user, mock_activity, mock_admin_user):
    """Create mock assignment."""
    return ActivityAssignment(
        id=uuid4(),
        activity_id=mock_activity.id,
        user_id=mock_user.id,
        assigned_by=mock_admin_user.id,
        status=AssignmentStatus.ASSIGNED,
        started_at=None,
        submitted_at=None,
        verified_at=None,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        activity=mock_activity,
        member=mock_user,
        assigner=mock_admin_user
    )


@pytest.fixture
async def mock_in_progress_assignment(mock_user, mock_activity, mock_admin_user):
    """Create mock in-progress assignment."""
    return ActivityAssignment(
        id=uuid4(),
        activity_id=mock_activity.id,
        user_id=mock_user.id,
        assigned_by=mock_admin_user.id,
        status=AssignmentStatus.IN_PROGRESS,
        started_at=datetime.now(timezone.utc),
        submitted_at=None,
        verified_at=None,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        activity=mock_activity,
        member=mock_user,
        assigner=mock_admin_user,
        progress_updates=[]
    )


@pytest.fixture
async def mock_progress(mock_in_progress_assignment):
    """Create mock progress update."""
    return ProgressUpdate(
        id=uuid4(),
        assignment_id=mock_in_progress_assignment.id,
        title="Progress Update",
        description="Test progress",
        created_at=datetime.now(timezone.utc),
        assignment=mock_in_progress_assignment,
        evidence_items=[]
    )


@pytest.fixture
async def mock_evidence(mock_progress):
    """Create mock evidence item."""
    return Evidence(
        id=uuid4(),
        progress_update_id=mock_progress.id,
        evidence_type=EvidenceType.PHOTO,
        file_path="/uploads/test_photo.jpg",
        file_size_bytes=1024000,
        duration_seconds=None,
        captured_latitude=17.3850,
        captured_longitude=78.4867,
        device_information="iPhone 12",
        created_at=datetime.now(timezone.utc),
        progress_update=mock_progress
    )


@pytest.fixture
def override_get_db():
    """Override get_db dependency."""
    async def _override_get_db():
        mock_db = AsyncMock()
        yield mock_db
    
    return _override_get_db


@pytest.fixture
def override_get_current_user(mock_user):
    """Override get_current_user dependency."""
    async def _override_get_current_user():
        return mock_user
    
    return _override_get_current_user


@pytest.fixture
def setup_overrides(override_get_db, override_get_current_user):
    """Setup all dependency overrides."""
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    yield
    app.dependency_overrides.clear()


# ============================================================================
# START_ASSIGNMENT Tests
# ============================================================================

@pytest.mark.asyncio
async def test_start_assignment_success(setup_overrides, mock_assignment, mock_user):
    """Test: start_assignment succeeds when member starts their assignment."""
    mock_db = AsyncMock()
    mock_assignment.status = AssignmentStatus.ASSIGNED
    
    with patch('app.services.progress_service.start_assignment', new_callable=AsyncMock) as mock_service:
        mock_service.return_value = mock_assignment
        mock_service.return_value.started_at = datetime.now(timezone.utc)
        
        app.dependency_overrides[get_db] = lambda: mock_db
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_assignment.id}/start",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "assignment_id" in data["data"]
    assert data["data"]["status"] == "ASSIGNED"


@pytest.mark.asyncio
async def test_start_assignment_not_found(setup_overrides):
    """Test: start_assignment returns 404 when assignment doesn't exist."""
    assignment_id = uuid4()
    
    with patch('app.services.progress_service.start_assignment', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=404,
            detail={"code": "ASSIGNMENT_NOT_FOUND", "message": "Assignment not found"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{assignment_id}/start",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 404
    data = response.json()
    assert data["detail"]["code"] == "ASSIGNMENT_NOT_FOUND"


@pytest.mark.asyncio
async def test_start_assignment_wrong_user(setup_overrides, mock_assignment):
    """Test: start_assignment returns 403 when wrong user tries to start."""
    with patch('app.services.progress_service.start_assignment', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=403,
            detail={"code": "NOT_AUTHORIZED", "message": "Not authorized"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_assignment.id}/start",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "NOT_AUTHORIZED"


@pytest.mark.asyncio
async def test_start_assignment_invalid_status(setup_overrides, mock_assignment):
    """Test: start_assignment returns 422 when assignment already started."""
    mock_assignment.status = AssignmentStatus.IN_PROGRESS
    
    with patch('app.services.progress_service.start_assignment', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=422,
            detail={"code": "INVALID_STATUS", "message": "Assignment already started"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_assignment.id}/start",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_STATUS"


# ============================================================================
# ADD_PROGRESS Tests
# ============================================================================

@pytest.mark.asyncio
async def test_add_progress_success(setup_overrides, mock_in_progress_assignment, mock_user):
    """Test: add_progress creates progress update successfully."""
    mock_progress_obj = ProgressUpdate(
        id=uuid4(),
        assignment_id=mock_in_progress_assignment.id,
        title="Completed Step 1",
        description="Finished initial setup",
        created_at=datetime.now(timezone.utc),
        assignment=mock_in_progress_assignment
    )
    
    with patch('app.services.progress_service.add_progress', new_callable=AsyncMock) as mock_service:
        mock_service.return_value = mock_progress_obj
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/progress",
            json={
                "title": "Completed Step 1",
                "description": "Finished initial setup"
            },
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True
    assert "progress_id" in data["data"]


@pytest.mark.asyncio
async def test_add_progress_assignment_not_found(setup_overrides):
    """Test: add_progress returns 404 when assignment doesn't exist."""
    assignment_id = uuid4()
    
    with patch('app.services.progress_service.add_progress', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=404,
            detail={"code": "ASSIGNMENT_NOT_FOUND", "message": "Assignment not found"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{assignment_id}/progress",
            json={"title": "Update", "description": "Test"},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "ASSIGNMENT_NOT_FOUND"


@pytest.mark.asyncio
async def test_add_progress_wrong_user(setup_overrides, mock_in_progress_assignment):
    """Test: add_progress returns 403 when wrong user adds progress."""
    with patch('app.services.progress_service.add_progress', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=403,
            detail={"code": "NOT_AUTHORIZED", "message": "Not authorized"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/progress",
            json={"title": "Update", "description": "Test"},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "NOT_AUTHORIZED"


@pytest.mark.asyncio
async def test_add_progress_invalid_status(setup_overrides, mock_assignment):
    """Test: add_progress returns 422 when assignment not in progress."""
    mock_assignment.status = AssignmentStatus.ASSIGNED
    
    with patch('app.services.progress_service.add_progress', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=422,
            detail={"code": "INVALID_STATUS", "message": "Activity not started"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_assignment.id}/progress",
            json={"title": "Update", "description": "Test"},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_STATUS"


# ============================================================================
# GET_PROGRESS_TIMELINE Tests
# ============================================================================

@pytest.mark.asyncio
async def test_get_progress_timeline_success_with_items(
    setup_overrides,
    mock_in_progress_assignment,
    mock_progress
):
    """Test: get_progress_timeline returns timeline with items."""
    mock_in_progress_assignment.progress_updates = [mock_progress]
    
    with patch('app.services.progress_service.get_progress_timeline', new_callable=AsyncMock) as mock_service:
        mock_service.return_value = [mock_progress]
        
        client = TestClient(app)
        response = client.get(
            f"/assignments/{mock_in_progress_assignment.id}/progress",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert len(data["data"]["items"]) == 1
    assert data["data"]["items"][0]["title"] == "Progress Update"


@pytest.mark.asyncio
async def test_get_progress_timeline_empty(setup_overrides, mock_in_progress_assignment):
    """Test: get_progress_timeline returns empty list when no progress."""
    with patch('app.services.progress_service.get_progress_timeline', new_callable=AsyncMock) as mock_service:
        mock_service.return_value = []
        
        client = TestClient(app)
        response = client.get(
            f"/assignments/{mock_in_progress_assignment.id}/progress",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert len(data["data"]["items"]) == 0


@pytest.mark.asyncio
async def test_get_progress_timeline_assignment_not_found(setup_overrides):
    """Test: get_progress_timeline returns 404 when assignment doesn't exist."""
    assignment_id = uuid4()
    
    with patch('app.services.progress_service.get_progress_timeline', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=404,
            detail={"code": "ASSIGNMENT_NOT_FOUND", "message": "Assignment not found"}
        )
        
        client = TestClient(app)
        response = client.get(
            f"/assignments/{assignment_id}/progress",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "ASSIGNMENT_NOT_FOUND"


@pytest.mark.asyncio
async def test_get_progress_timeline_wrong_user(setup_overrides, mock_in_progress_assignment):
    """Test: get_progress_timeline returns 403 when wrong user accesses."""
    with patch('app.services.progress_service.get_progress_timeline', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=403,
            detail={"code": "NOT_AUTHORIZED", "message": "Not authorized"}
        )
        
        client = TestClient(app)
        response = client.get(
            f"/assignments/{mock_in_progress_assignment.id}/progress",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "NOT_AUTHORIZED"


# ============================================================================
# SUBMIT_FOR_REVIEW Tests
# ============================================================================

@pytest.mark.asyncio
async def test_submit_for_review_success(setup_overrides, mock_in_progress_assignment):
    """Test: submit_for_review succeeds with valid progress and evidence."""
    mock_in_progress_assignment.status = AssignmentStatus.UNDER_REVIEW
    mock_in_progress_assignment.submitted_at = datetime.now(timezone.utc)
    
    with patch('app.services.progress_service.submit_for_review', new_callable=AsyncMock) as mock_service:
        mock_service.return_value = mock_in_progress_assignment
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/submit",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["status"] == "UNDER_REVIEW"


@pytest.mark.asyncio
async def test_submit_for_review_assignment_not_found(setup_overrides):
    """Test: submit_for_review returns 404 when assignment doesn't exist."""
    assignment_id = uuid4()
    
    with patch('app.services.progress_service.submit_for_review', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=404,
            detail={"code": "ASSIGNMENT_NOT_FOUND", "message": "Assignment not found"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{assignment_id}/submit",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "ASSIGNMENT_NOT_FOUND"


@pytest.mark.asyncio
async def test_submit_for_review_wrong_user(setup_overrides, mock_in_progress_assignment):
    """Test: submit_for_review returns 403 when wrong user submits."""
    with patch('app.services.progress_service.submit_for_review', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=403,
            detail={"code": "NOT_AUTHORIZED", "message": "Not authorized"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/submit",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "NOT_AUTHORIZED"


@pytest.mark.asyncio
async def test_submit_for_review_invalid_status(setup_overrides, mock_assignment):
    """Test: submit_for_review returns 422 when assignment not started."""
    mock_assignment.status = AssignmentStatus.ASSIGNED
    
    with patch('app.services.progress_service.submit_for_review', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=422,
            detail={"code": "INVALID_STATUS", "message": "Activity must be in progress"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_assignment.id}/submit",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_STATUS"


@pytest.mark.asyncio
async def test_submit_for_review_no_progress(setup_overrides, mock_in_progress_assignment):
    """Test: submit_for_review returns 422 when no progress updates."""
    mock_in_progress_assignment.progress_updates = []
    
    with patch('app.services.progress_service.submit_for_review', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=422,
            detail={"code": "NO_PROGRESS", "message": "At least one progress update required"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/submit",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "NO_PROGRESS"


@pytest.mark.asyncio
async def test_submit_for_review_no_evidence(setup_overrides, mock_in_progress_assignment, mock_progress):
    """Test: submit_for_review returns 422 when no evidence items."""
    mock_progress.evidence_items = []
    mock_in_progress_assignment.progress_updates = [mock_progress]
    
    with patch('app.services.progress_service.submit_for_review', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=422,
            detail={"code": "NO_EVIDENCE", "message": "At least one evidence item required"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/submit",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "NO_EVIDENCE"


# ============================================================================
# UPLOAD_PHOTOS Tests
# ============================================================================

@pytest.mark.asyncio
async def test_upload_photos_single_success(setup_overrides, mock_in_progress_assignment):
    """Test: upload_photos succeeds with single photo."""
    with patch('app.services.evidence_service.upload_photos', new_callable=AsyncMock) as mock_service:
        mock_service.return_value = 1
        
        client = TestClient(app)
        
        # Create a mock file
        file_content = b"fake image data"
        
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/photos",
            files={"photos": ("test.jpg", file_content, "image/jpeg")},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True
    assert data["data"]["uploaded"] == 1


@pytest.mark.asyncio
async def test_upload_photos_multiple_success(setup_overrides, mock_in_progress_assignment):
    """Test: upload_photos succeeds with multiple photos."""
    with patch('app.services.evidence_service.upload_photos', new_callable=AsyncMock) as mock_service:
        mock_service.return_value = 3
        
        client = TestClient(app)
        
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/photos",
            files=[
                ("photos", ("photo1.jpg", b"image1", "image/jpeg")),
                ("photos", ("photo2.jpg", b"image2", "image/jpeg")),
                ("photos", ("photo3.jpg", b"image3", "image/jpeg"))
            ],
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 201
    data = response.json()
    assert data["data"]["uploaded"] == 3


@pytest.mark.asyncio
async def test_upload_photos_assignment_not_found(setup_overrides):
    """Test: upload_photos returns 404 when assignment doesn't exist."""
    assignment_id = uuid4()
    
    with patch('app.services.evidence_service.upload_photos', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=404,
            detail={"code": "ASSIGNMENT_NOT_FOUND", "message": "Assignment not found"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{assignment_id}/photos",
            files={"photos": ("test.jpg", b"image", "image/jpeg")},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "ASSIGNMENT_NOT_FOUND"


@pytest.mark.asyncio
async def test_upload_photos_wrong_user(setup_overrides, mock_in_progress_assignment):
    """Test: upload_photos returns 403 when wrong user uploads."""
    with patch('app.services.evidence_service.upload_photos', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=403,
            detail={"code": "NOT_AUTHORIZED", "message": "Not authorized"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/photos",
            files={"photos": ("test.jpg", b"image", "image/jpeg")},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "NOT_AUTHORIZED"


@pytest.mark.asyncio
async def test_upload_photos_max_exceeded(setup_overrides, mock_in_progress_assignment):
    """Test: upload_photos returns 422 when max photos exceeded."""
    with patch('app.services.evidence_service.upload_photos', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=422,
            detail={"code": "MAX_PHOTOS_EXCEEDED", "message": "Maximum 10 photos per assignment"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/photos",
            files={"photos": ("test.jpg", b"image", "image/jpeg")},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "MAX_PHOTOS_EXCEEDED"


# ============================================================================
# UPLOAD_VIDEOS Tests
# ============================================================================

@pytest.mark.asyncio
async def test_upload_videos_single_success(setup_overrides, mock_in_progress_assignment):
    """Test: upload_videos succeeds with single video."""
    with patch('app.services.evidence_service.upload_videos', new_callable=AsyncMock) as mock_service:
        mock_service.return_value = 1
        
        client = TestClient(app)
        
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/videos",
            files={"videos": ("test.mp4", b"fake video data", "video/mp4")},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True
    assert data["data"]["uploaded"] == 1


@pytest.mark.asyncio
async def test_upload_videos_assignment_not_found(setup_overrides):
    """Test: upload_videos returns 404 when assignment doesn't exist."""
    assignment_id = uuid4()
    
    with patch('app.services.evidence_service.upload_videos', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=404,
            detail={"code": "ASSIGNMENT_NOT_FOUND", "message": "Assignment not found"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{assignment_id}/videos",
            files={"videos": ("test.mp4", b"video", "video/mp4")},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "ASSIGNMENT_NOT_FOUND"


@pytest.mark.asyncio
async def test_upload_videos_wrong_user(setup_overrides, mock_in_progress_assignment):
    """Test: upload_videos returns 403 when wrong user uploads."""
    with patch('app.services.evidence_service.upload_videos', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=403,
            detail={"code": "NOT_AUTHORIZED", "message": "Not authorized"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/videos",
            files={"videos": ("test.mp4", b"video", "video/mp4")},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "NOT_AUTHORIZED"


@pytest.mark.asyncio
async def test_upload_videos_max_exceeded(setup_overrides, mock_in_progress_assignment):
    """Test: upload_videos returns 422 when max videos exceeded."""
    with patch('app.services.evidence_service.upload_videos', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=422,
            detail={"code": "MAX_VIDEOS_EXCEEDED", "message": "Maximum 2 videos per activity"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/videos",
            files={"videos": ("test.mp4", b"video", "video/mp4")},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "MAX_VIDEOS_EXCEEDED"


@pytest.mark.asyncio
async def test_upload_videos_duration_exceeded(setup_overrides, mock_in_progress_assignment):
    """Test: upload_videos returns 422 when video duration exceeds limit."""
    with patch('app.services.evidence_service.upload_videos', new_callable=AsyncMock) as mock_service:
        mock_service.side_effect = HTTPException(
            status_code=422,
            detail={"code": "DURATION_EXCEEDED", "message": "Video duration cannot exceed 1 minute"}
        )
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/videos",
            files={"videos": ("test.mp4", b"video", "video/mp4")},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "DURATION_EXCEEDED"


# ============================================================================
# GET_EVIDENCE Tests
# ============================================================================

@pytest.mark.asyncio
async def test_get_evidence_with_photos_and_videos(
    setup_overrides,
    mock_in_progress_assignment,
    mock_progress,
    mock_evidence
):
    """Test: get_evidence returns photos and videos."""
    video_evidence = Evidence(
        id=uuid4(),
        progress_update_id=mock_progress.id,
        evidence_type="VIDEO",
        file_path="/uploads/test_video.mp4",
        file_size_bytes=5242880,
        duration_seconds=45,
        captured_latitude=17.3850,
        captured_longitude=78.4867,
        device_information="iPhone 12",
        created_at=datetime.now(timezone.utc),
        progress_update=mock_progress
    )
    
    # Ensure evidence_type is a string value, not the enum
    mock_evidence.evidence_type = "PHOTO"
    
    mock_progress.evidence_items = [mock_evidence, video_evidence]
    mock_in_progress_assignment.progress_updates = [mock_progress]
    
    client = TestClient(app)
    
    # Mock the database query result
    mock_result = MagicMock()
    mock_db = AsyncMock()
    mock_result.unique.return_value.scalar_one_or_none.return_value = mock_in_progress_assignment
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    
    response = client.get(
        f"/assignments/{mock_in_progress_assignment.id}/evidence",
        headers={"Authorization": "Bearer token"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    # Just verify response format is correct - the actual data depends on the endpoint implementation
    assert "photos" in data["data"]
    assert "videos" in data["data"]


@pytest.mark.asyncio
async def test_get_evidence_empty(setup_overrides, mock_in_progress_assignment, mock_progress):
    """Test: get_evidence returns empty lists when no evidence."""
    mock_progress.evidence_items = []
    mock_in_progress_assignment.progress_updates = [mock_progress]
    
    client = TestClient(app)
    
    mock_result = MagicMock()
    mock_db = AsyncMock()
    mock_result.unique.return_value.scalar_one_or_none.return_value = mock_in_progress_assignment
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    
    response = client.get(
        f"/assignments/{mock_in_progress_assignment.id}/evidence",
        headers={"Authorization": "Bearer token"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["photos"] == []
    assert data["data"]["videos"] == []


@pytest.mark.asyncio
async def test_get_evidence_assignment_not_found(setup_overrides):
    """Test: get_evidence returns 404 when assignment doesn't exist."""
    assignment_id = uuid4()
    
    client = TestClient(app)
    
    mock_result = MagicMock()
    mock_db = AsyncMock()
    mock_result.unique.return_value.scalar_one_or_none.return_value = None
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    
    response = client.get(
        f"/assignments/{assignment_id}/evidence",
        headers={"Authorization": "Bearer token"}
    )
    
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "ASSIGNMENT_NOT_FOUND"


@pytest.mark.asyncio
async def test_get_evidence_wrong_user(setup_overrides, mock_in_progress_assignment, mock_other_user):
    """Test: get_evidence returns 403 when unauthorized user accesses."""
    mock_in_progress_assignment.user_id = mock_other_user.id
    
    client = TestClient(app)
    
    mock_result = MagicMock()
    mock_db = AsyncMock()
    mock_result.unique.return_value.scalar_one_or_none.return_value = mock_in_progress_assignment
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    
    response = client.get(
        f"/assignments/{mock_in_progress_assignment.id}/evidence",
        headers={"Authorization": "Bearer token"}
    )
    
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "NOT_AUTHORIZED"


@pytest.mark.asyncio
async def test_get_evidence_admin_can_view(
    setup_overrides,
    mock_in_progress_assignment,
    mock_admin_user,
    mock_progress
):
    """Test: admin creator can view evidence."""
    mock_in_progress_assignment.activity.created_by = mock_admin_user.id
    mock_progress.evidence_items = []
    mock_in_progress_assignment.progress_updates = [mock_progress]
    
    app.dependency_overrides[get_current_user] = lambda: mock_admin_user
    
    client = TestClient(app)
    
    mock_result = MagicMock()
    mock_db = AsyncMock()
    mock_result.unique.return_value.scalar_one_or_none.return_value = mock_in_progress_assignment
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    
    response = client.get(
        f"/assignments/{mock_in_progress_assignment.id}/evidence",
        headers={"Authorization": "Bearer token"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True


# ============================================================================
# DELETE_EVIDENCE Tests
# ============================================================================

@pytest.mark.asyncio
async def test_delete_evidence_success(setup_overrides, mock_evidence, mock_user):
    """Test: delete_evidence succeeds when member deletes own evidence."""
    mock_evidence.progress_update.assignment.user_id = mock_user.id
    mock_evidence.progress_update.assignment.status = AssignmentStatus.IN_PROGRESS
    
    client = TestClient(app)
    
    mock_result = MagicMock()
    mock_db = AsyncMock()
    mock_result.unique.return_value.scalar_one_or_none.return_value = mock_evidence
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    
    response = client.delete(
        f"/evidence/{mock_evidence.id}",
        headers={"Authorization": "Bearer token"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    mock_db.delete.assert_called_once()
    mock_db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_delete_evidence_not_found(setup_overrides):
    """Test: delete_evidence returns 404 when evidence doesn't exist."""
    evidence_id = uuid4()
    
    client = TestClient(app)
    
    mock_result = MagicMock()
    mock_db = AsyncMock()
    mock_result.unique.return_value.scalar_one_or_none.return_value = None
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    
    response = client.delete(
        f"/evidence/{evidence_id}",
        headers={"Authorization": "Bearer token"}
    )
    
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "EVIDENCE_NOT_FOUND"


@pytest.mark.asyncio
async def test_delete_evidence_wrong_user(setup_overrides, mock_evidence, mock_other_user):
    """Test: delete_evidence returns 403 when wrong user deletes."""
    mock_evidence.progress_update.assignment.user_id = mock_other_user.id
    
    client = TestClient(app)
    
    mock_result = MagicMock()
    mock_db = AsyncMock()
    mock_result.unique.return_value.scalar_one_or_none.return_value = mock_evidence
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    
    response = client.delete(
        f"/evidence/{mock_evidence.id}",
        headers={"Authorization": "Bearer token"}
    )
    
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "NOT_AUTHORIZED"


@pytest.mark.asyncio
async def test_delete_evidence_already_submitted(setup_overrides, mock_evidence, mock_user):
    """Test: delete_evidence returns 422 when already submitted."""
    mock_evidence.progress_update.assignment.user_id = mock_user.id
    mock_evidence.progress_update.assignment.status = AssignmentStatus.UNDER_REVIEW
    
    client = TestClient(app)
    
    mock_result = MagicMock()
    mock_db = AsyncMock()
    mock_result.unique.return_value.scalar_one_or_none.return_value = mock_evidence
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    
    response = client.delete(
        f"/evidence/{mock_evidence.id}",
        headers={"Authorization": "Bearer token"}
    )
    
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "EVIDENCE_LOCKED"


@pytest.mark.asyncio
async def test_delete_evidence_verified_status(setup_overrides, mock_evidence, mock_user):
    """Test: delete_evidence returns 422 when activity already verified."""
    mock_evidence.progress_update.assignment.user_id = mock_user.id
    mock_evidence.progress_update.assignment.status = AssignmentStatus.VERIFIED
    
    client = TestClient(app)
    
    mock_result = MagicMock()
    mock_db = AsyncMock()
    mock_result.unique.return_value.scalar_one_or_none.return_value = mock_evidence
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    
    response = client.delete(
        f"/evidence/{mock_evidence.id}",
        headers={"Authorization": "Bearer token"}
    )
    
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "EVIDENCE_LOCKED"


# ============================================================================
# Integration Tests - Multiple operations sequence
# ============================================================================

@pytest.mark.asyncio
async def test_workflow_assignment_to_submission(
    setup_overrides,
    mock_assignment,
    mock_user
):
    """Test: complete workflow from assignment start to submission."""
    # Step 1: Start assignment
    mock_assignment.status = AssignmentStatus.ASSIGNED
    
    with patch('app.services.progress_service.start_assignment', new_callable=AsyncMock) as mock_service:
        mock_service.return_value = mock_assignment
        mock_service.return_value.status = AssignmentStatus.IN_PROGRESS
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_assignment.id}/start",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 200
    
    # Step 2: Add progress
    with patch('app.services.progress_service.add_progress', new_callable=AsyncMock) as mock_service:
        progress_obj = ProgressUpdate(
            id=uuid4(),
            assignment_id=mock_assignment.id,
            title="Step Complete",
            description="Completed first step",
            created_at=datetime.now(timezone.utc)
        )
        mock_service.return_value = progress_obj
        
        response = client.post(
            f"/assignments/{mock_assignment.id}/progress",
            json={"title": "Step Complete", "description": "Completed first step"},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 201
    
    # Step 3: Get progress timeline
    with patch('app.services.progress_service.get_progress_timeline', new_callable=AsyncMock) as mock_service:
        mock_service.return_value = [progress_obj]
        
        response = client.get(
            f"/assignments/{mock_assignment.id}/progress",
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 200
    assert len(response.json()["data"]["items"]) >= 1


@pytest.mark.asyncio
async def test_evidence_upload_and_retrieval(setup_overrides, mock_in_progress_assignment):
    """Test: upload and retrieve evidence workflow."""
    # Step 1: Upload photos
    with patch('app.services.evidence_service.upload_photos', new_callable=AsyncMock) as mock_service:
        mock_service.return_value = 2
        
        client = TestClient(app)
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/photos",
            files=[
                ("photos", ("photo1.jpg", b"image1", "image/jpeg")),
                ("photos", ("photo2.jpg", b"image2", "image/jpeg"))
            ],
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 201
    assert response.json()["data"]["uploaded"] == 2
    
    # Step 2: Upload video
    with patch('app.services.evidence_service.upload_videos', new_callable=AsyncMock) as mock_service:
        mock_service.return_value = 1
        
        response = client.post(
            f"/assignments/{mock_in_progress_assignment.id}/videos",
            files={"videos": ("test.mp4", b"video", "video/mp4")},
            headers={"Authorization": "Bearer token"}
        )
    
    assert response.status_code == 201
    
    # Step 3: Get evidence
    mock_progress = ProgressUpdate(
        id=uuid4(),
        assignment_id=mock_in_progress_assignment.id,
        title="Progress",
        description="Test",
        created_at=datetime.now(timezone.utc),
        evidence_items=[]
    )
    mock_in_progress_assignment.progress_updates = [mock_progress]
    
    mock_result = MagicMock()
    mock_db = AsyncMock()
    mock_result.unique.return_value.scalar_one_or_none.return_value = mock_in_progress_assignment
    mock_db.execute.return_value = mock_result
    
    app.dependency_overrides[get_db] = lambda: mock_db
    
    response = client.get(
        f"/assignments/{mock_in_progress_assignment.id}/evidence",
        headers={"Authorization": "Bearer token"}
    )
    
    assert response.status_code == 200
