"""Integration tests for notification triggers in core business operations."""

import pytest
from uuid import uuid4
from datetime import datetime, timezone
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.notification import Notification, NotificationStatus, NotificationType
from app.models.activity import Activity, ActivityStatus, ActivityPriority
from app.models.activity_assignment import ActivityAssignment, AssignmentStatus, AssignmentSource
from app.models.session import Session, SessionStatus
from app.models.user import User, UserRole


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
        geojson={"type": "Polygon", "coordinates": [[]]},
    )
    test_db.add(session)
    await test_db.commit()
    await test_db.refresh(session)
    return session


@pytest.fixture
async def test_activity(test_db, test_admin_user, test_session):
    """Create a published test activity."""
    activity = Activity(
        id=uuid4(),
        title="Test Activity",
        description="Test activity for notification testing",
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
async def member_token(test_member_user):
    """Create JWT token for member user."""
    token = create_access_token(data={"sub": str(test_member_user.id)})
    return token


# ============================================================================
# Test: Volunteer Self-Selection → ACTIVITY_ASSIGNED Notification
# ============================================================================

@pytest.mark.asyncio
async def test_volunteer_self_selection_creates_activity_assigned_notification(
    test_db: AsyncSession,
    test_member_user: User,
    test_activity: Activity,
    member_token: str,
    override_get_db
):
    """Test: ACTIVITY_ASSIGNED notification is created when volunteer selects activity."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{test_activity.id}/choose",
            headers={"Authorization": f"Bearer {member_token}"}
        )
    
    assert response.status_code == 201, f"Expected 201, got {response.status_code}: {response.text}"
    
    # Verify ACTIVITY_ASSIGNED notification was created
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.ACTIVITY_ASSIGNED
        )
    )
    notifications = result.scalars().all()
    
    assert len(notifications) == 1, "Exactly one ACTIVITY_ASSIGNED notification should be created"
    
    notification = notifications[0]
    assert notification.user_id == test_member_user.id
    assert notification.type == NotificationType.ACTIVITY_ASSIGNED
    assert notification.status == NotificationStatus.UNREAD
    assert "selected" in notification.title.lower()
    assert test_activity.title in notification.message


# ============================================================================
# Test: CHECK_IN → CHECK_IN Notification
# ============================================================================

@pytest.mark.asyncio
async def test_check_in_creates_check_in_notification(
    test_db: AsyncSession,
    test_member_user: User,
    test_session: Session,
    member_token: str,
    override_get_db
):
    """Test: CHECK_IN notification is created when volunteer checks in."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/attendance/check-in",
            headers={"Authorization": f"Bearer {member_token}"},
            json={
                "session_id": str(test_session.id),
                "latitude": 17.385144,
                "longitude": 78.486571,
                "gps_accuracy_meters": 10,
                "photo_reference": "photo_123"
            }
        )
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    
    # Verify CHECK_IN notification was created
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.CHECK_IN
        )
    )
    notifications = result.scalars().all()
    
    assert len(notifications) >= 1, "At least one CHECK_IN notification should be created"
    
    notification = notifications[-1]
    assert notification.user_id == test_member_user.id
    assert notification.type == NotificationType.CHECK_IN
    assert notification.status == NotificationStatus.UNREAD
    assert "checked in" in notification.title.lower()
