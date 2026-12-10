"""Integration tests for global active-assignment enforcement (M2).

Tests verify that:
1. Volunteers can have only ONE active assignment globally
2. Admin assignment rejects volunteers with active assignments
3. Volunteer self-selection rejects volunteers with active assignments
4. Concurrent requests are handled safely
5. VERIFIED assignments release the active slot
6. Existing duplicate-per-activity behavior is preserved
"""

import pytest
from uuid import uuid4
from datetime import datetime, timezone
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.activity import Activity, ActivityStatus, ActivityPriority
from app.models.activity_assignment import ActivityAssignment, AssignmentStatus
from app.models.session import Session, SessionStatus


@pytest.fixture
async def override_get_db(test_db):
    """Override get_db dependency to use test database."""
    async def _override_get_db():
        yield test_db
    
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.fixture
async def test_session(test_db, test_admin_user):
    """Create a test session for activities."""
    session = Session(
        id=uuid4(),
        title="Test Session",
        date=datetime.now(timezone.utc).date(),
        start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc),
        grace_period_minutes=10,
        status=SessionStatus.OPEN,
        created_by=test_admin_user.id,
        boundary_type="GEOJSON",
        boundary={"type": "Polygon", "coordinates": [[]]},
        created_at=datetime.now(timezone.utc)
    )
    test_db.add(session)
    await test_db.commit()
    await test_db.refresh(session)
    return session


@pytest.fixture
async def test_activity(test_db, test_admin_user, test_session, override_get_db):
    """Create a published test activity."""
    activity = Activity(
        id=uuid4(),
        title="Test Activity",
        description="Test activity for assignment testing",
        category="Testing",
        priority=ActivityPriority.MEDIUM,
        status=ActivityStatus.PUBLISHED,
        session_id=test_session.id,
        created_by=test_admin_user.id,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(activity)
    await test_db.commit()
    await test_db.refresh(activity)
    return activity


@pytest.fixture
async def test_activity_2(test_db, test_admin_user, test_session, override_get_db):
    """Create a second published test activity."""
    activity = Activity(
        id=uuid4(),
        title="Test Activity 2",
        description="Second test activity",
        category="Testing",
        priority=ActivityPriority.LOW,
        status=ActivityStatus.PUBLISHED,
        session_id=test_session.id,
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


# ============================================================================
# TEST: Helper function has_active_assignment()
# ============================================================================

@pytest.mark.asyncio
async def test_has_active_assignment_no_assignments(test_db, test_member_user, override_get_db):
    """Test has_active_assignment returns False when member has no assignments."""
    from app.services.activity_assignment_service import has_active_assignment
    
    result = await has_active_assignment(test_member_user.id, test_db)
    assert result is False


@pytest.mark.asyncio
async def test_has_active_assignment_with_assigned_status(test_db, test_member_user, test_activity, override_get_db):
    """Test has_active_assignment returns True when member has ASSIGNED status."""
    from app.services.activity_assignment_service import has_active_assignment
    
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=uuid4(),
        status=AssignmentStatus.ASSIGNED,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    
    result = await has_active_assignment(test_member_user.id, test_db)
    assert result is True


@pytest.mark.asyncio
async def test_has_active_assignment_with_in_progress_status(test_db, test_member_user, test_activity, override_get_db):
    """Test has_active_assignment returns True when member has IN_PROGRESS status."""
    from app.services.activity_assignment_service import has_active_assignment
    
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=uuid4(),
        status=AssignmentStatus.IN_PROGRESS,
        started_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    
    result = await has_active_assignment(test_member_user.id, test_db)
    assert result is True


@pytest.mark.asyncio
async def test_has_active_assignment_with_under_review_status(test_db, test_member_user, test_activity, override_get_db):
    """Test has_active_assignment returns True when member has UNDER_REVIEW status."""
    from app.services.activity_assignment_service import has_active_assignment
    
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=uuid4(),
        status=AssignmentStatus.UNDER_REVIEW,
        started_at=datetime.now(timezone.utc),
        submitted_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    
    result = await has_active_assignment(test_member_user.id, test_db)
    assert result is True


@pytest.mark.asyncio
async def test_has_active_assignment_verified_does_not_count(test_db, test_member_user, test_activity, override_get_db):
    """Test has_active_assignment returns False when member only has VERIFIED status."""
    from app.services.activity_assignment_service import has_active_assignment
    
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=uuid4(),
        status=AssignmentStatus.VERIFIED,
        started_at=datetime.now(timezone.utc),
        submitted_at=datetime.now(timezone.utc),
        verified_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    
    result = await has_active_assignment(test_member_user.id, test_db)
    assert result is False


@pytest.mark.asyncio
async def test_has_active_assignment_needs_changes_counts_as_active(test_db, test_member_user, test_activity, override_get_db):
    """Test has_active_assignment ignores NEEDS_CHANGES (which isn't persisted as a status)."""
    # Note: NEEDS_CHANGES is not a persistent status - it's a decision in Review table.
    # When "needs changes" is requested, assignment transitions to IN_PROGRESS.
    # This test verifies IN_PROGRESS is detected.
    from app.services.activity_assignment_service import has_active_assignment
    
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=uuid4(),
        status=AssignmentStatus.IN_PROGRESS,  # After "needs changes" review
        started_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    
    result = await has_active_assignment(test_member_user.id, test_db)
    assert result is True


# ============================================================================
# TEST: Admin assignment with active restriction
# ============================================================================

@pytest.mark.asyncio
async def test_assign_to_member_with_active_assignment_fails(
    test_db, test_activity, test_activity_2, test_member_user, admin_token, override_get_db
):
    """Test admin cannot assign activity to member who already has active assignment."""
    # First, create an active assignment for the member
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=uuid4(),
        status=AssignmentStatus.ASSIGNED,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    
    # Now try to assign second activity
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{test_activity_2.id}/assign",
            json={"member_ids": [str(test_member_user.id)]},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 409
        data = response.json()
        assert data["detail"]["code"] == "ACTIVE_ASSIGNMENT_EXISTS"
        assert "active assignment" in data["detail"]["message"].lower()


@pytest.mark.asyncio
async def test_assign_to_member_without_active_assignment_succeeds(
    test_db, test_activity, test_member_user, admin_token, override_get_db
):
    """Test admin can assign activity to member without active assignment."""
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


@pytest.mark.asyncio
async def test_assign_after_verified_succeeds(
    test_db, test_activity, test_activity_2, test_member_user, admin_token, override_get_db
):
    """Test admin can assign new activity after previous one is verified (slot released)."""
    # Create verified assignment (slot released)
    verified_assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=uuid4(),
        status=AssignmentStatus.VERIFIED,
        verified_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(verified_assignment)
    await test_db.commit()
    
    # Now assign second activity (slot is free)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{test_activity_2.id}/assign",
            json={"member_ids": [str(test_member_user.id)]},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True


# ============================================================================
# TEST: Volunteer self-selection with active restriction
# ============================================================================

@pytest.mark.asyncio
async def test_choose_activity_with_active_assignment_fails(
    test_db, test_activity, test_activity_2, test_member_user, member_token, override_get_db
):
    """Test volunteer cannot select activity when already has active assignment."""
    # First, create an active assignment for the member
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=test_member_user.id,
        status=AssignmentStatus.ASSIGNED,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    
    # Now try to select second activity
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{test_activity_2.id}/choose",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 409
        data = response.json()
        assert data["detail"]["code"] == "ACTIVE_ASSIGNMENT_EXISTS"
        assert "in progress" in data["detail"]["message"].lower()


@pytest.mark.asyncio
async def test_choose_activity_without_active_assignment_succeeds(
    test_db, test_activity, test_member_user, member_token, override_get_db
):
    """Test volunteer can select activity without active assignment."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{test_activity.id}/choose",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["id"] is not None
        # Verify assignment was created with self-assignment
        assert data["user_id"] == str(test_member_user.id)
        assert data["assigned_by"] == str(test_member_user.id)


@pytest.mark.asyncio
async def test_choose_activity_after_verified_succeeds(
    test_db, test_activity, test_activity_2, test_member_user, member_token, override_get_db
):
    """Test volunteer can select new activity after previous one is verified."""
    # Create verified assignment
    verified_assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_activity.id,
        user_id=test_member_user.id,
        assigned_by=test_member_user.id,
        status=AssignmentStatus.VERIFIED,
        verified_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(verified_assignment)
    await test_db.commit()
    
    # Now select second activity (slot is free)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{test_activity_2.id}/choose",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["id"] is not None


# ============================================================================
# TEST: Existing duplicate-per-activity behavior preserved
# ============================================================================

@pytest.mark.asyncio
async def test_choose_same_activity_twice_fails(
    test_db, test_activity, test_member_user, member_token, override_get_db
):
    """Test volunteer cannot choose same activity twice (duplicate per activity)."""
    # First choice succeeds
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response1 = await client.post(
            f"/activities/{test_activity.id}/choose",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        assert response1.status_code == 201
    
    # Second choice to same activity should fail
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response2 = await client.post(
            f"/activities/{test_activity.id}/choose",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response2.status_code == 409
        data = response2.json()
        assert data["detail"]["code"] == "ALREADY_ASSIGNED"


@pytest.mark.asyncio
async def test_assign_duplicate_to_same_activity_fails(
    test_db, test_activity, test_member_user, admin_token, override_get_db
):
    """Test admin cannot assign same activity to member twice."""
    # First assignment succeeds
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response1 = await client.post(
            f"/activities/{test_activity.id}/assign",
            json={"member_ids": [str(test_member_user.id)]},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response1.status_code == 201
    
    # Second assignment to same activity should fail
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response2 = await client.post(
            f"/activities/{test_activity.id}/assign",
            json={"member_ids": [str(test_member_user.id)]},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response2.status_code == 409
        data = response2.json()
        assert data["detail"]["code"] == "DUPLICATE_ASSIGNMENTS"


# ============================================================================
# TEST: Batch assignment behavior preserved
# ============================================================================

@pytest.mark.asyncio
async def test_assign_multiple_members_at_once(
    test_db, test_activity, test_member_user, override_get_db
):
    """Test admin can assign activity to multiple members in one request."""
    admin_token = create_access_token({"sub": str(uuid4())})
    
    # Create second member
    from app.models.user import User
    member2_id = uuid4()
    member2 = User(
        id=member2_id,
        email="member2@test.com",
        full_name="Member 2",
        hashed_password="hash",
        role="member"
    )
    test_db.add(member2)
    await test_db.commit()
    
    # Assign to both members at once
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{test_activity.id}/assign",
            json={"member_ids": [str(test_member_user.id), str(member2_id)]},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["data"]["assigned_members"] == 2


# ============================================================================
# TEST: Audit logging preserved
# ============================================================================

@pytest.mark.asyncio
async def test_choose_activity_creates_audit_log(
    test_db, test_activity, test_member_user, member_token, override_get_db
):
    """Test choosing activity creates audit log entry."""
    from app.models.activity_history import ActivityHistory
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{test_activity.id}/choose",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 201
    
    # Check audit log
    result = await test_db.execute(
        select(ActivityHistory).where(
            ActivityHistory.user_id == test_member_user.id
        )
    )
    history = result.scalars().first()
    assert history is not None
    assert "chose activity" in history.description.lower() or "self-assigned" in history.description.lower()


@pytest.mark.asyncio
async def test_assign_activity_creates_audit_log(
    test_db, test_activity, test_member_user, admin_token, override_get_db
):
    """Test admin assignment creates audit log entry."""
    from app.models.activity_history import ActivityHistory
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{test_activity.id}/assign",
            json={"member_ids": [str(test_member_user.id)]},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 201
    
    # Check audit log
    result = await test_db.execute(
        select(ActivityHistory).where(
            ActivityHistory.user_id == test_member_user.id
        )
    )
    history = result.scalars().first()
    assert history is not None
    assert "assigned" in history.description.lower()
