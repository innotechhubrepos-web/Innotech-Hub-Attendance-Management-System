"""Test M21 audit integration in activity operations."""
import pytest
from uuid import uuid4
from sqlalchemy import select

from app.models.activity import Activity, ActivityStatus
from app.models.activity_history import ActivityHistory, HistoryCategory, ActivityType


@pytest.mark.asyncio
async def test_activity_creation_creates_audit_record(test_admin_user, test_db):
    """Test that creating an activity generates an audit record."""
    from app.services.activity_service import create_activity
    from app.schemas.activity import ActivityCreate
    
    # Create activity
    data = ActivityCreate(
        title="Test Activity",
        description="Test Description",
        category="Education",
        priority="MEDIUM",
        session_id=None
    )
    
    activity = await create_activity(
        data=data,
        admin_id=test_admin_user.id,
        db=test_db
    )
    
    # Verify audit record was created
    result = await test_db.execute(
        select(ActivityHistory).where(
            ActivityHistory.user_id == test_admin_user.id,
            ActivityHistory.category == HistoryCategory.ADMIN,
            ActivityHistory.title == "Activity Created"
        )
    )
    audit_record = result.scalar_one_or_none()
    
    assert audit_record is not None
    assert audit_record.actor_id == test_admin_user.id
    assert "Test Activity" in audit_record.description
    assert audit_record.new_values is not None
    assert audit_record.new_values["status"] == "DRAFT"


@pytest.mark.asyncio
async def test_activity_update_creates_audit_record(test_admin_user, test_db):
    """Test that updating an activity generates an audit record with before/after values."""
    from app.services.activity_service import create_activity, update_activity
    from app.schemas.activity import ActivityCreate, ActivityUpdate
    
    # Create activity
    data = ActivityCreate(
        title="Original Title",
        description="Original Description",
        category="Education",
        priority="LOW",
        session_id=None
    )
    
    activity = await create_activity(
        data=data,
        admin_id=test_admin_user.id,
        db=test_db
    )
    
    # Update activity
    update_data = ActivityUpdate(
        title="Updated Title",
        priority="HIGH"
    )
    
    await update_activity(
        activity_id=activity.id,
        update_data=update_data,
        admin_id=test_admin_user.id,
        db=test_db
    )
    
    # Verify audit record was created
    result = await test_db.execute(
        select(ActivityHistory).where(
            ActivityHistory.user_id == test_admin_user.id,
            ActivityHistory.activity_type == ActivityType.ACTIVITY_UPDATED,
            ActivityHistory.title == "Activity Updated"
        )
    )
    audit_record = result.scalar_one_or_none()
    
    assert audit_record is not None
    assert audit_record.previous_values is not None
    assert audit_record.previous_values["title"] == "Original Title"
    assert audit_record.previous_values["priority"] == "LOW"
    assert audit_record.new_values is not None
    assert audit_record.new_values["title"] == "Updated Title"
    assert audit_record.new_values["priority"] == "HIGH"


@pytest.mark.asyncio
async def test_admin_assignment_creates_audit_record(test_admin_user, test_member_user, test_db):
    """Test that admin assigning activity to member generates audit record."""
    from app.services.activity_service import create_activity, publish_activity
    from app.services.activity_assignment_service import assign_members
    from app.schemas.activity import ActivityCreate
    from app.schemas.activity_assignment import AssignmentCreate
    
    # Create and publish activity
    data = ActivityCreate(
        title="Assigned Activity",
        description="Test",
        category="Education",
        priority="MEDIUM",
        session_id=None
    )
    
    activity = await create_activity(
        data=data,
        admin_id=test_admin_user.id,
        db=test_db
    )
    
    await publish_activity(
        activity_id=activity.id,
        admin_id=test_admin_user.id,
        db=test_db
    )
    
    # Assign to member
    assignment_data = AssignmentCreate(member_ids=[test_member_user.id])
    await assign_members(
        activity_id=activity.id,
        data=assignment_data,
        admin_id=test_admin_user.id,
        db=test_db
    )
    
    # Verify audit record was created for member
    result = await test_db.execute(
        select(ActivityHistory).where(
            ActivityHistory.user_id == test_member_user.id,
            ActivityHistory.actor_id == test_admin_user.id,
            ActivityHistory.activity_type == ActivityType.ACTIVITY_ASSIGNED,
            ActivityHistory.title == "Activity Assigned by Admin"
        )
    )
    audit_record = result.scalar_one_or_none()
    
    assert audit_record is not None
    assert audit_record.user_id == test_member_user.id  # Affected user
    assert audit_record.actor_id == test_admin_user.id  # Admin performed action
    assert audit_record.category == HistoryCategory.ADMIN


@pytest.mark.asyncio
async def test_session_creation_creates_audit_record(test_admin_user, test_db):
    """Test that creating a session generates an audit record."""
    from app.services.sessions_service import create_session
    from app.schemas.session import SessionCreate
    from datetime import datetime, timedelta, timezone
    
    # Create session
    now = datetime.now(timezone.utc)
    data = SessionCreate(
        title="Test Session",
        purpose="Testing",
        date=now.date(),
        start_time=now,
        end_time=now + timedelta(hours=2),
        grace_period_minutes=15,
        boundary_type="GEOJSON",
        boundary={
            "type": "Polygon",
            "coordinates": [[[0, 0], [0, 1], [1, 1], [1, 0], [0, 0]]]
        },
        gps_update_interval=30,
        outside_grace_period=5,
        auto_timeout_minutes=10
    )
    
    session = await create_session(
        data=data,
        admin_id=test_admin_user.id,
        db=test_db
    )
    
    # Verify audit record was created
    result = await test_db.execute(
        select(ActivityHistory).where(
            ActivityHistory.user_id == test_admin_user.id,
            ActivityHistory.event_id == session.id,
            ActivityHistory.title == "Session Created"
        )
    )
    audit_record = result.scalar_one_or_none()
    
    assert audit_record is not None
    assert audit_record.actor_id == test_admin_user.id
    assert "Test Session" in audit_record.description
    assert audit_record.category == HistoryCategory.ADMIN
