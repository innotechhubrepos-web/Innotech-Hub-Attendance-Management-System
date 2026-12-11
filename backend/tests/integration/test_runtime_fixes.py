"""
Integration tests for runtime fixes - verifying actual HTTP flows.
Tests Issues #1, #3, #5 from browser evidence.
"""
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from datetime import datetime, timezone

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.activity import Activity, ActivityStatus, ActivityPriority
from app.models.activity_assignment import ActivityAssignment, AssignmentStatus
from app.models.emergency_ticket import EmergencyTicket, TicketStatus
from app.models.attendance import AttendanceRecord
from app.models.activity_history import ActivityHistory, HistoryCategory, ActivityType
import uuid


@pytest.fixture
async def override_get_db(test_db):
    """Override get_db dependency - creates fresh session per request."""
    # Access the async engine from the session's internal bind attribute
    engine = getattr(test_db, '_async_engine', None) or getattr(test_db, 'bind', None)
    
    if engine is None:
        # Fallback: try to get from get_bind()
        bind = test_db.get_bind()
        if hasattr(bind, '_proxied'):
            # It's an AsyncConnection, get its engine
            engine = bind._proxied.engine if hasattr(bind._proxied, 'engine') else bind._proxied
        else:
            engine = bind
    
    async def _override_get_db():
        # Create a new session for each request (mimics production behavior)
        async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with async_session_maker() as session:
            yield session
            await session.close()
    
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def admin_token(test_admin_user):
    """Get admin JWT token."""
    return create_access_token({"sub": str(test_admin_user.id)})


@pytest.fixture
def member_token(test_member_user):
    """Get member JWT token."""
    return create_access_token({"sub": str(test_member_user.id)})


@pytest.mark.asyncio
async def test_issue1_assignment_detail_returns_correct_fields(
    test_admin_user,
    test_member_user,
    admin_token: str,
    member_token: str,
    test_db: AsyncSession,
    override_get_db
):
    """
    Issue #1: Verify GET /assignments/{id} returns correct envelope structure.
    Browser showed HTTP 200 with correct envelope but page failed to load.
    """
    # Create activity and assignment
    activity = Activity(
        id=uuid.uuid4(),
        title="Test Activity",
        description="Test",
        category="community_service",
        priority=ActivityPriority.MEDIUM,
        status=ActivityStatus.PUBLISHED,
        created_by=test_admin_user.id  # Use actual admin user ID
    )
    test_db.add(activity)
    await test_db.commit()
    
    assignment = ActivityAssignment(
        id=uuid.uuid4(),
        activity_id=activity.id,
        user_id=test_member_user.id,  # Use actual member user ID
        assigned_by=test_admin_user.id,  # Required: who made the assignment
        status=AssignmentStatus.IN_PROGRESS
    )
    test_db.add(assignment)
    await test_db.commit()
    
    # Test: GET /assignments/{id} as member
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.get(
            f"/assignments/{assignment.id}",
            headers={"Authorization": f"Bearer {member_token}"}
        )
    
    assert response.status_code == 200
    data = response.json()
    
    # Verify envelope structure
    assert data["success"] is True
    assert "message" in data
    assert "data" in data
    
    # Verify required fields in data
    assignment_data = data["data"]
    assert "assignment_id" in assignment_data
    assert "activity_id" in assignment_data
    assert "member_id" in assignment_data
    assert "status" in assignment_data
    assert assignment_data["status"] == "IN_PROGRESS"
    assert "assigned_at" in assignment_data
    
    # These can be None but must exist
    assert "started_at" in assignment_data
    assert "submitted_at" in assignment_data
    assert "verified_at" in assignment_data


@pytest.mark.asyncio
async def test_issue3_emergency_approval_creates_volunteer_notification(
    test_admin_user,
    test_member_user,
    test_session,  # Use the existing test_session fixture
    admin_token: str,
    member_token: str,
    test_db: AsyncSession,
    override_get_db
):
    """
    Issue #3: Verify emergency approval creates notification for VOLUNTEER, not admin.
    Backend creates ActivityHistory with user_id=volunteer_id and category=NOTIFICATION.
    """
    # Create attendance with correct fields
    attendance = AttendanceRecord(
        id=uuid.uuid4(),
        session_id=test_session.id,  # Use the fixture's session
        member_id=test_member_user.id,  # Use actual member user ID
        latitude=0.0,
        longitude=0.0,
        gps_accuracy_meters=10.0,
        distance_meters=50.0,
        photo_path="test.jpg",
        checked_out=False  # Boolean flag
    )
    test_db.add(attendance)
    await test_db.commit()
    
    ticket = EmergencyTicket(
        id=uuid.uuid4(),
        attendance_id=attendance.id,
        user_id=test_member_user.id,  # Use actual member user ID
        event_id=test_session.id,
        reason="Emergency",
        description="Need to leave",
        status=TicketStatus.PENDING
    )
    test_db.add(ticket)
    await test_db.commit()
    
    # Admin approves ticket
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.post(
            f"/tickets/{ticket.id}/approve",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"admin_notes": "Approved"}
        )
    
    assert response.status_code == 200
    
    # Verify notification was created for VOLUNTEER
    from sqlalchemy import select
    result = await test_db.execute(
        select(ActivityHistory).where(
            ActivityHistory.user_id == test_member_user.id,
            ActivityHistory.category == HistoryCategory.NOTIFICATION,
            ActivityHistory.activity_type == ActivityType.EMERGENCY_APPROVED
        )
    )
    notification = result.scalar_one_or_none()
    
    assert notification is not None, "Notification should be created for volunteer"
    assert notification.user_id == test_member_user.id, "Notification user_id must be volunteer, not admin"
    assert notification.title == "Emergency Leave Approved"
    assert "approved" in notification.description.lower()


@pytest.mark.asyncio
async def test_issue5_submit_for_review_transitions_status(
    test_admin_user,
    test_member_user,
    member_token: str,
    test_db: AsyncSession,
    override_get_db
):
    """
    Issue #5: Verify POST /assignments/{id}/submit transitions IN_PROGRESS → UNDER_REVIEW.
    """
    # Create activity, assignment, and minimal progress/evidence
    activity = Activity(
        id=uuid.uuid4(),
        title="Test Activity",
        description="Test",
        category="community_service",
        priority=ActivityPriority.MEDIUM,
        status=ActivityStatus.PUBLISHED,
        created_by=test_admin_user.id  # Use actual admin user ID
    )
    test_db.add(activity)
    
    assignment = ActivityAssignment(
        id=uuid.uuid4(),
        activity_id=activity.id,
        user_id=test_member_user.id,  # Use actual member user ID
        assigned_by=test_admin_user.id,  # Required: who made the assignment
        status=AssignmentStatus.IN_PROGRESS
    )
    test_db.add(assignment)
    await test_db.commit()
    
    # Add progress update and evidence (required by contract)
    from app.models.progress_update import ProgressUpdate
    from app.models.evidence import Evidence, EvidenceType
    
    progress = ProgressUpdate(
        id=uuid.uuid4(),
        assignment_id=assignment.id,
        title="Progress",
        description="Done",
        created_at=datetime.now(timezone.utc)  # Required field
    )
    test_db.add(progress)
    await test_db.commit()
    
    evidence = Evidence(
        id=uuid.uuid4(),
        progress_update_id=progress.id,
        evidence_type=EvidenceType.PHOTO,
        file_path="test.jpg",
        file_size_bytes=1024,  # Required field
        created_at=datetime.now(timezone.utc)  # Required field
    )
    test_db.add(evidence)
    await test_db.commit()
    
    # Submit for review
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.post(
            f"/assignments/{assignment.id}/submit",
            headers={"Authorization": f"Bearer {member_token}"}
        )
    
    assert response.status_code == 200
    data = response.json()
    
    # Verify response structure
    assert data["success"] is True
    assert "data" in data
    assert data["data"]["status"] == "UNDER_REVIEW"
    assert "submitted_at" in data["data"]
    
    # Verify database was updated
    await test_db.refresh(assignment)
    assert assignment.status == AssignmentStatus.UNDER_REVIEW
    assert assignment.submitted_at is not None
