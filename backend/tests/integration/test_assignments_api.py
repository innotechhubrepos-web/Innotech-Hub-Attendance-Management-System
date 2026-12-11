"""Integration tests for activity assignment API."""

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
        description="Test activity for assignment testing",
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
async def test_draft_activity(test_db, test_admin_user, override_get_db):
    """Create a draft test activity."""
    activity = Activity(
        id=uuid4(),
        title="Draft Activity",
        description="Draft activity for testing",
        category="Testing",
        priority=ActivityPriority.LOW,
        status=ActivityStatus.DRAFT,
        created_by=test_admin_user.id,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(activity)
    await test_db.commit()
    await test_db.refresh(activity)
    return activity


@pytest.fixture
async def admin_token(test_admin_user):
    """Create admin JWT token."""
    return create_access_token({"sub": str(test_admin_user.id)})


@pytest.fixture
async def member_token(test_member_user):
    """Create member JWT token."""
    return create_access_token({"sub": str(test_member_user.id)})


@pytest.mark.asyncio
async def test_assign_activity_as_admin(test_db, test_activity, test_member_user, admin_token, override_get_db):
    """Test assigning activity as admin."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{test_activity.id}/assign",
            json={"member_ids": [str(test_member_user.id)]},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["assigned_members"] == 1
        assert data["data"]["activity_id"] == str(test_activity.id)


@pytest.mark.asyncio
async def test_assign_activity_as_member_forbidden(test_db, test_activity, test_member_user, member_token, override_get_db):
    """Test that members cannot assign activities."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{test_activity.id}/assign",
            json={"member_ids": [str(test_member_user.id)]},
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_assign_draft_activity_fails(test_db, test_draft_activity, test_member_user, admin_token, override_get_db):
    """Test that draft activities cannot be assigned."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{test_draft_activity.id}/assign",
            json={"member_ids": [str(test_member_user.id)]},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 409
        data = response.json()
        assert data["detail"]["code"] == "ACTIVITY_NOT_PUBLISHED"


@pytest.mark.asyncio
async def test_assign_duplicate_prevents(test_db, test_activity, test_member_user, admin_token, override_get_db):
    """Test duplicate assignment prevention."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # First assignment
        response1 = await client.post(
            f"/activities/{test_activity.id}/assign",
            json={"member_ids": [str(test_member_user.id)]},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response1.status_code == 201
        
        # Second assignment (duplicate)
        response2 = await client.post(
            f"/activities/{test_activity.id}/assign",
            json={"member_ids": [str(test_member_user.id)]},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response2.status_code == 409
        data = response2.json()
        assert data["detail"]["code"] == "DUPLICATE_ASSIGNMENTS"


@pytest.mark.asyncio
async def test_get_activity_assignments(test_db, test_activity, test_member_user, admin_token, override_get_db):
    """Test retrieving activity assignments."""
    # Create assignment first
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=test_activity.created_by,
        status=AssignmentStatus.ASSIGNED,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            f"/activities/{test_activity.id}/assignments",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]) == 1
        assert data["data"][0]["member_id"] == str(test_member_user.id)
        assert data["data"][0]["status"] == "ASSIGNED"


@pytest.mark.asyncio
async def test_get_activity_assignments_as_member_forbidden(test_db, test_activity, member_token, override_get_db):
    """Test that members cannot view activity assignments list."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            f"/activities/{test_activity.id}/assignments",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_member_assignments(test_db, test_activity, test_member_user, member_token, override_get_db):
    """Test getting member's own assignments."""
    # Create assignment
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=test_activity.created_by,
        status=AssignmentStatus.ASSIGNED,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/assignments/me",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]["items"]) == 1
        assert data["data"]["items"][0]["activity_id"] == str(test_activity.id)
        assert data["data"]["items"][0]["title"] == "Test Activity"
        assert data["data"]["pagination"]["total_records"] == 1


@pytest.mark.asyncio
async def test_get_member_assignments_pagination(test_db, test_member_user, test_admin_user, member_token, override_get_db):
    """Test pagination of member assignments."""
    # Create multiple assignments
    for i in range(25):
        activity = Activity(
            id=uuid4(),
            title=f"Activity {i}",
            category="Testing",
            priority=ActivityPriority.LOW,
            status=ActivityStatus.PUBLISHED,
            created_by=test_admin_user.id,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        test_db.add(activity)
        await test_db.flush()
        
        assignment = ActivityAssignment(
            id=uuid4(),
            activity_id=activity.id,
            user_id=test_member_user.id,
            assigned_by=test_admin_user.id,
            status=AssignmentStatus.ASSIGNED,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        test_db.add(assignment)
    
    await test_db.commit()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Get first page
        response = await client.get(
            "/assignments/me?page=1&page_size=20",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["items"]) == 20
        assert data["data"]["pagination"]["total_records"] == 25
        assert data["data"]["pagination"]["total_pages"] == 2
        assert data["data"]["pagination"]["page"] == 1
        
        # Get second page
        response2 = await client.get(
            "/assignments/me?page=2&page_size=20",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response2.status_code == 200
        data2 = response2.json()
        assert len(data2["data"]["items"]) == 5
        assert data2["data"]["pagination"]["page"] == 2


@pytest.mark.asyncio
async def test_remove_assignment(test_db, test_activity, test_member_user, admin_token, override_get_db):
    """Test removing an assignment."""
    # Create assignment
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=test_activity.created_by,
        status=AssignmentStatus.ASSIGNED,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.delete(
            f"/assignments/{assignment.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["message"] == "Assignment removed successfully."


@pytest.mark.asyncio
async def test_remove_assignment_as_member_forbidden(test_db, test_activity, test_member_user, member_token, override_get_db):
    """Test that members cannot remove assignments."""
    # Create assignment
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=test_activity.created_by,
        status=AssignmentStatus.ASSIGNED,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.delete(
            f"/assignments/{assignment.id}",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_remove_started_assignment_fails(test_db, test_activity, test_member_user, admin_token, override_get_db):
    """Test that started assignments cannot be removed."""
    # Create started assignment
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=test_activity.created_by,
        status=AssignmentStatus.IN_PROGRESS,
        started_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.delete(
            f"/assignments/{assignment.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 409
        data = response.json()
        assert data["detail"]["code"] == "ASSIGNMENT_STARTED"


@pytest.mark.asyncio
async def test_assign_invalid_member_fails(test_db, test_activity, admin_token, override_get_db):
    """Test that assigning to non-existent member fails."""
    fake_member_id = uuid4()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{test_activity.id}/assign",
            json={"member_ids": [str(fake_member_id)]},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "INVALID_MEMBERS"


@pytest.mark.asyncio
async def test_assign_activity_not_found(test_db, test_member_user, admin_token, override_get_db):
    """Test assigning non-existent activity."""
    fake_activity_id = uuid4()
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{fake_activity_id}/assign",
            json={"member_ids": [str(test_member_user.id)]},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["code"] == "ACTIVITY_NOT_FOUND"
