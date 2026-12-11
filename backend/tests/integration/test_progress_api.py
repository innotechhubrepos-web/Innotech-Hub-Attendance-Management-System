"""Integration tests for activity progress API."""

import pytest
from uuid import uuid4
from datetime import datetime, timezone
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.activity import Activity, ActivityStatus, ActivityPriority
from app.models.activity_assignment import ActivityAssignment, AssignmentStatus


@pytest.fixture
async def override_get_db(test_db):
    """Override get_db dependency to use test database."""
    async def _override_get_db():
        yield test_db
    
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.fixture
async def test_activity(test_db, test_admin_user, override_get_db):
    """Create a published test activity."""
    activity = Activity(
        id=uuid4(),
        title="Test Activity",
        description="Test activity for progress testing",
        category="Testing",
        priority=ActivityPriority.MEDIUM,
        status=ActivityStatus.PUBLISHED,
        created_by=test_admin_user.id,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(activity)
    await test_db.commit()
    await test_db.refresh(activity)
    return activity


@pytest.fixture
async def test_assignment(test_db, test_activity, test_member_user, test_admin_user, override_get_db):
    """Create a test assignment."""
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=test_admin_user.id,
        status=AssignmentStatus.ASSIGNED,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    await test_db.refresh(assignment)
    return assignment


@pytest.fixture
async def admin_token(test_admin_user):
    """Create admin JWT token."""
    return create_access_token({"sub": str(test_admin_user.id)})


@pytest.fixture
async def member_token(test_member_user):
    """Create member JWT token."""
    return create_access_token({"sub": str(test_member_user.id)})


@pytest.mark.asyncio
async def test_start_assignment_success(test_db, test_assignment, member_token, override_get_db):
    """Test starting an assignment successfully."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/assignments/{test_assignment.id}/start",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["status"] == "IN_PROGRESS"
        assert data["data"]["started_at"] is not None


@pytest.mark.asyncio
async def test_start_assignment_wrong_user(test_db, test_assignment, admin_token, override_get_db):
    """Test that non-assigned user cannot start assignment."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/assignments/{test_assignment.id}/start",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_add_progress_success(test_db, test_assignment, member_token, override_get_db):
    """Test adding progress update successfully."""
    # First start the assignment
    test_assignment.status = AssignmentStatus.IN_PROGRESS
    test_assignment.started_at = datetime.now(timezone.utc)
    await test_db.commit()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/assignments/{test_assignment.id}/progress",
            json={
                "title": "Setup Complete",
                "description": "Completed initial setup tasks"
            },
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert "progress_id" in data["data"]


@pytest.mark.asyncio
async def test_add_progress_wrong_user(test_db, test_assignment, admin_token, override_get_db):
    """Test that non-assigned user cannot add progress."""
    test_assignment.status = AssignmentStatus.IN_PROGRESS
    await test_db.commit()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/assignments/{test_assignment.id}/progress",
            json={
                "title": "Test",
                "description": "Test description"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_progress_timeline(test_db, test_assignment, member_token, override_get_db):
    """Test retrieving progress timeline."""
    from app.models.progress_update import ProgressUpdate
    
    # Add a progress update
    progress = ProgressUpdate(
        id=uuid4(),
        assignment_id=test_assignment.id,
        title="Test Progress",
        description="Test description",
        created_at=datetime.now(timezone.utc)
    )
    test_db.add(progress)
    await test_db.commit()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            f"/assignments/{test_assignment.id}/progress",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]["items"]) == 1
        assert data["data"]["items"][0]["title"] == "Test Progress"


@pytest.mark.asyncio
async def test_submit_for_review_no_progress(test_db, test_assignment, member_token, override_get_db):
    """Test that submission fails without progress updates."""
    test_assignment.status = AssignmentStatus.IN_PROGRESS
    await test_db.commit()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/assignments/{test_assignment.id}/submit",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 409
        data = response.json()
        assert data["detail"]["code"] == "NO_PROGRESS_UPDATES"


@pytest.mark.asyncio
async def test_submit_for_review_no_evidence(test_db, test_assignment, member_token, override_get_db):
    """Test that submission fails without evidence."""
    from app.models.progress_update import ProgressUpdate
    
    test_assignment.status = AssignmentStatus.IN_PROGRESS
    await test_db.commit()
    
    # Add progress without evidence
    progress = ProgressUpdate(
        id=uuid4(),
        assignment_id=test_assignment.id,
        title="Test Progress",
        description="Test description",
        created_at=datetime.now(timezone.utc)
    )
    test_db.add(progress)
    await test_db.commit()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/assignments/{test_assignment.id}/submit",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 409
        data = response.json()
        assert data["detail"]["code"] == "NO_EVIDENCE"


@pytest.mark.asyncio
async def test_submit_for_review_success(test_db, test_assignment, member_token, override_get_db):
    """Test successful submission for review."""
    from app.models.progress_update import ProgressUpdate
    from app.models.evidence import Evidence
    
    test_assignment.status = AssignmentStatus.IN_PROGRESS
    await test_db.commit()
    
    # Add progress with evidence
    progress = ProgressUpdate(
        id=uuid4(),
        assignment_id=test_assignment.id,
        title="Test Progress",
        description="Test description",
        created_at=datetime.now(timezone.utc)
    )
    test_db.add(progress)
    await test_db.flush()
    
    evidence = Evidence(
        id=uuid4(),
        progress_update_id=progress.id,
        evidence_type="PHOTO",
        file_path="/media/test.jpg",
        file_size_bytes=1024,
        created_at=datetime.now(timezone.utc)
    )
    test_db.add(evidence)
    await test_db.commit()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/assignments/{test_assignment.id}/submit",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["status"] == "UNDER_REVIEW"
        assert data["data"]["submitted_at"] is not None


@pytest.mark.asyncio
async def test_get_assignment_details(test_db, test_assignment, member_token, override_get_db):
    """Test retrieving assignment details."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            f"/assignments/{test_assignment.id}",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["assignment_id"] == str(test_assignment.id)
        assert data["data"]["activity_id"] == str(test_assignment.activity_id)
        assert data["data"]["status"] == "ASSIGNED"
