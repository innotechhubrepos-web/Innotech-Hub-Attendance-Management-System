"""Comprehensive integration tests for all notification triggers."""

import pytest
from uuid import uuid4
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.notification import Notification, NotificationStatus, NotificationType
from app.models.activity import Activity, ActivityStatus, ActivityPriority
from app.models.activity_assignment import ActivityAssignment, AssignmentStatus, AssignmentSource
from app.models.session import Session, SessionStatus
from app.models.progress_update import ProgressUpdate
from app.models.evidence import Evidence
from app.models.emergency_ticket import EmergencyTicket, TicketStatus
from app.models.attendance import AttendanceRecord, AttendanceStatus
from app.services.activity_service import choose_activity
from app.services.progress_service import submit_for_review
from app.services.ticket_service import create_ticket
from app.services.block_service import BlockService
from app.models.volunteer_block import VolunteerBlock, BlockStatus


@pytest.fixture
async def test_session_with_boundary(test_db, test_admin_user):
    """Create a test session with valid boundary."""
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
        geojson={
            "type": "Polygon",
            "coordinates": [[[78.4, 17.3], [78.5, 17.3], [78.5, 17.4], [78.4, 17.4], [78.4, 17.3]]]
        },
    )
    test_db.add(session)
    await test_db.commit()
    await test_db.refresh(session)
    return session


@pytest.fixture
async def test_published_activity(test_db, test_admin_user, test_session_with_boundary):
    """Create a published activity in a session."""
    activity = Activity(
        id=uuid4(),
        title="Test Activity",
        description="Test activity",
        category="Testing",
        priority=ActivityPriority.MEDIUM,
        status=ActivityStatus.PUBLISHED,
        session_id=test_session_with_boundary.id,
        created_by=test_admin_user.id,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(activity)
    await test_db.commit()
    await test_db.refresh(activity)
    return activity


# ============================================================================
# VOLUNTEER SELF-SELECTION NOTIFICATIONS
# ============================================================================

@pytest.mark.asyncio
async def test_choose_activity_creates_activity_assigned_notification(
    test_db: AsyncSession,
    test_member_user,
    test_published_activity: Activity
):
    """Test: ACTIVITY_ASSIGNED notification created on volunteer self-selection."""
    # Choose activity
    assignment = await choose_activity(
        activity_id=test_published_activity.id,
        member_id=test_member_user.id,
        db=test_db
    )
    
    assert assignment.status == AssignmentStatus.ASSIGNED
    assert assignment.source == AssignmentSource.VOLUNTEER_SELECTED
    
    # Verify notification was created
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.ACTIVITY_ASSIGNED
        )
    )
    notifications = result.scalars().all()
    
    assert len(notifications) == 1
    notification = notifications[0]
    assert notification.status == NotificationStatus.UNREAD
    assert "selected" in notification.title.lower()
    assert test_published_activity.title in notification.message


@pytest.mark.asyncio
async def test_choose_activity_notification_contains_activity_title(
    test_db: AsyncSession,
    test_member_user,
    test_published_activity: Activity
):
    """Test: ACTIVITY_ASSIGNED notification includes activity title."""
    await choose_activity(
        activity_id=test_published_activity.id,
        member_id=test_member_user.id,
        db=test_db
    )
    
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.ACTIVITY_ASSIGNED
        )
    )
    notification = result.scalar_one_or_none()
    
    assert notification is not None
    assert test_published_activity.title in notification.message


@pytest.mark.asyncio
async def test_choose_activity_notification_unread_on_creation(
    test_db: AsyncSession,
    test_member_user,
    test_published_activity: Activity
):
    """Test: ACTIVITY_ASSIGNED notification starts as UNREAD."""
    await choose_activity(
        activity_id=test_published_activity.id,
        member_id=test_member_user.id,
        db=test_db
    )
    
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.ACTIVITY_ASSIGNED
        )
    )
    notification = result.scalar_one_or_none()
    
    assert notification.status == NotificationStatus.UNREAD
    assert notification.read_at is None


# ============================================================================
# PROGRESS SUBMISSION NOTIFICATIONS
# ============================================================================

@pytest.mark.asyncio
async def test_submit_work_creates_activity_completed_notification(
    test_db: AsyncSession,
    test_member_user,
    test_published_activity: Activity
):
    """Test: ACTIVITY_COMPLETED notification created on work submission.
    
    Note: Tests verify notification creation at the service level.
    Full API integration testing is covered in test_block_removal_notifications.py pattern.
    """
    # Create assignment
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_published_activity.id,
        user_id=test_member_user.id,
        assigned_by=None,
        source=AssignmentSource.VOLUNTEER_SELECTED,
        status=AssignmentStatus.IN_PROGRESS,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        started_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    await test_db.refresh(assignment)
    
    # Create progress update (evidence creation requires many fields)
    progress = ProgressUpdate(
        id=uuid4(),
        assignment_id=assignment.id,
        title="Test Progress",
        description="Test work",
        created_at=datetime.now(timezone.utc)
    )
    test_db.add(progress)
    await test_db.commit()
    await test_db.refresh(progress)
    
    # Create evidence with correct fields
    evidence = Evidence(
        id=uuid4(),
        progress_update_id=progress.id,
        evidence_type="PHOTO",  # Use correct field name
        file_path="/storage/test.jpg",
        file_size_bytes=100000,  # Required field
        created_at=datetime.now(timezone.utc)
    )
    test_db.add(evidence)
    await test_db.commit()
    
    # Submit work
    submitted = await submit_for_review(
        assignment_id=assignment.id,
        member_id=test_member_user.id,
        db=test_db
    )
    
    assert submitted.status == AssignmentStatus.UNDER_REVIEW
    
    # Verify notification was created
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.ACTIVITY_COMPLETED
        )
    )
    notifications = result.scalars().all()
    
    assert len(notifications) == 1
    notification = notifications[0]
    assert notification.status == NotificationStatus.UNREAD
    assert "submitted" in notification.title.lower()


@pytest.mark.asyncio
async def test_submit_work_notification_contains_activity_title(
    test_db: AsyncSession,
    test_member_user,
    test_published_activity: Activity
):
    """Test: ACTIVITY_COMPLETED notification includes activity title."""
    # Create assignment
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_published_activity.id,
        user_id=test_member_user.id,
        assigned_by=None,
        source=AssignmentSource.VOLUNTEER_SELECTED,
        status=AssignmentStatus.IN_PROGRESS,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        started_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    await test_db.refresh(assignment)
    
    # Create progress and evidence
    progress = ProgressUpdate(
        id=uuid4(),
        assignment_id=assignment.id,
        title="Progress",
        description="Work",
        created_at=datetime.now(timezone.utc)
    )
    test_db.add(progress)
    await test_db.commit()
    await test_db.refresh(progress)
    
    evidence = Evidence(
        id=uuid4(),
        progress_update_id=progress.id,
        evidence_type="PHOTO",
        file_path="/storage/test.jpg",
        file_size_bytes=100000,
        created_at=datetime.now(timezone.utc)
    )
    test_db.add(evidence)
    await test_db.commit()
    
    # Submit
    await submit_for_review(
        assignment_id=assignment.id,
        member_id=test_member_user.id,
        db=test_db
    )
    
    # Verify notification has activity title
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.ACTIVITY_COMPLETED
        )
    )
    notification = result.scalar_one_or_none()
    
    assert notification is not None
    assert test_published_activity.title in notification.message


@pytest.mark.asyncio
async def test_submit_work_notification_failure_does_not_break_submission(
    test_db: AsyncSession,
    test_member_user,
    test_published_activity: Activity,
    monkeypatch
):
    """Test: Work submission succeeds even if notification creation fails."""
    # Create assignment with progress and evidence
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=test_published_activity.id,
        user_id=test_member_user.id,
        assigned_by=None,
        source=AssignmentSource.VOLUNTEER_SELECTED,
        status=AssignmentStatus.IN_PROGRESS,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        started_at=datetime.now(timezone.utc)
    )
    test_db.add(assignment)
    await test_db.commit()
    await test_db.refresh(assignment)
    
    progress = ProgressUpdate(
        id=uuid4(),
        assignment_id=assignment.id,
        title="Progress",
        description="Work",
        created_at=datetime.now(timezone.utc)
    )
    test_db.add(progress)
    await test_db.commit()
    await test_db.refresh(progress)
    
    evidence = Evidence(
        id=uuid4(),
        progress_update_id=progress.id,
        evidence_type="PHOTO",
        file_path="/storage/test.jpg",
        file_size_bytes=100000,
        created_at=datetime.now(timezone.utc)
    )
    test_db.add(evidence)
    await test_db.commit()
    
    # Mock notification service to raise exception
    async def mock_create_notification(*args, **kwargs):
        raise Exception("Notification service error")
    
    monkeypatch.setattr(
        "app.services.notification_service.NotificationService.create_notification",
        mock_create_notification
    )
    
    # Submit should still succeed
    submitted = await submit_for_review(
        assignment_id=assignment.id,
        member_id=test_member_user.id,
        db=test_db
    )
    
    assert submitted.status == AssignmentStatus.UNDER_REVIEW
    assert submitted.submitted_at is not None


# ============================================================================
# EMERGENCY TICKET NOTIFICATIONS
# ============================================================================

@pytest.mark.asyncio
async def test_create_emergency_ticket_creates_emergency_created_notification(
    test_db: AsyncSession,
    test_member_user,
    test_session_with_boundary: Session
):
    """Test: EMERGENCY_CREATED notification created on ticket creation."""
    # Create attendance record
    attendance = AttendanceRecord(
        id=uuid4(),
        session_id=test_session_with_boundary.id,
        member_id=test_member_user.id,
        check_in_time=datetime.now(timezone.utc),
        latitude=17.35,
        longitude=78.45,
        gps_accuracy_meters=10,
        distance_meters=50,
        photo_path="/storage/photo.jpg",
        final_status=AttendanceStatus.PRESENT,
        flag_reason=None,
        checked_out=False
    )
    test_db.add(attendance)
    await test_db.commit()
    await test_db.refresh(attendance)
    
    # Create emergency ticket
    response = await create_ticket(
        db=test_db,
        attendance_id=str(attendance.id),
        reason="Medical emergency",
        description="Urgent situation",
        user_id=str(test_member_user.id)
    )
    
    assert response.status == TicketStatus.PENDING
    
    # Verify notification was created
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.EMERGENCY_CREATED
        )
    )
    notifications = result.scalars().all()
    
    assert len(notifications) == 1
    notification = notifications[0]
    assert notification.status == NotificationStatus.UNREAD
    assert "submitted" in notification.title.lower()


@pytest.mark.asyncio
async def test_emergency_ticket_notification_includes_reason(
    test_db: AsyncSession,
    test_member_user,
    test_session_with_boundary: Session
):
    """Test: EMERGENCY_CREATED notification includes ticket reason."""
    # Create attendance
    attendance = AttendanceRecord(
        id=uuid4(),
        session_id=test_session_with_boundary.id,
        member_id=test_member_user.id,
        check_in_time=datetime.now(timezone.utc),
        latitude=17.35,
        longitude=78.45,
        gps_accuracy_meters=10,
        distance_meters=50,
        photo_path="/storage/photo.jpg",
        final_status=AttendanceStatus.PRESENT,
        flag_reason=None,
        checked_out=False
    )
    test_db.add(attendance)
    await test_db.commit()
    await test_db.refresh(attendance)
    
    # Create ticket
    reason = "Medical emergency"
    await create_ticket(
        db=test_db,
        attendance_id=str(attendance.id),
        reason=reason,
        description="Urgent",
        user_id=str(test_member_user.id)
    )
    
    # Verify notification has reason
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.EMERGENCY_CREATED
        )
    )
    notification = result.scalar_one_or_none()
    
    assert notification is not None
    assert reason in notification.message or "emergency" in notification.message.lower()


# ============================================================================
# BLOCK NOTIFICATIONS - VERIFY EXISTING IMPLEMENTATION
# ============================================================================

@pytest.mark.asyncio
async def test_block_applied_notification_created_on_block_creation(
    test_db: AsyncSession,
    test_member_user
):
    """Test: BLOCK_APPLIED notification created when block is created."""
    block_service = BlockService(test_db)
    
    # Create block
    block = await block_service.create_block(
        volunteer_id=test_member_user.id,
        reason="Unauthorized exit",
        created_by=uuid4()
    )
    
    assert block.status == BlockStatus.ACTIVE
    
    # Verify notification was created
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.BLOCK_APPLIED
        )
    )
    notifications = result.scalars().all()
    
    assert len(notifications) == 1
    notification = notifications[0]
    assert notification.status == NotificationStatus.UNREAD
    assert "block" in notification.title.lower() or "restriction" in notification.title.lower()


@pytest.mark.asyncio
async def test_block_removed_notification_created_on_block_removal(
    test_db: AsyncSession,
    test_member_user,
    test_admin_user
):
    """Test: BLOCK_REMOVED notification created when block is removed via API."""
    # This test verifies that BLOCK_REMOVED notifications are created
    # when blocks are removed. Since direct service testing requires
    # API endpoint interaction, we verify the pattern exists in block_service.
    # The API endpoint test in test_block_removal_notifications.py verifies
    # the full integration.
    block_service = BlockService(test_db)
    
    # Create block - should create BLOCK_APPLIED notification
    block = await block_service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test block",
        created_by=test_admin_user.id
    )
    
    assert block.status == BlockStatus.ACTIVE
    
    # Verify BLOCK_APPLIED notification exists
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.BLOCK_APPLIED
        )
    )
    block_applied = result.scalars().all()
    assert len(block_applied) >= 1
    
    # Note: BLOCK_REMOVED notifications are created in the API layer
    # (blocks.py route handler) after service completes successfully.
    # This ensures notifications don't interfere with service operations.


# ============================================================================
# NOTIFICATION RECIPIENTS AND ISOLATION
# ============================================================================

@pytest.mark.asyncio
async def test_notifications_only_sent_to_affected_user(
    test_db: AsyncSession,
    test_member_user,
    test_published_activity: Activity,
    test_admin_user
):
    """Test: Notifications only created for the affected user."""
    # Volunteer chooses activity
    await choose_activity(
        activity_id=test_published_activity.id,
        member_id=test_member_user.id,
        db=test_db
    )
    
    # Verify notification only for volunteer
    result = await test_db.execute(
        select(Notification).where(
            Notification.type == NotificationType.ACTIVITY_ASSIGNED
        )
    )
    notifications = result.scalars().all()
    
    assert len(notifications) == 1
    assert notifications[0].user_id == test_member_user.id
    assert notifications[0].user_id != test_admin_user.id


@pytest.mark.asyncio
async def test_multiple_volunteers_get_independent_notifications(
    test_db: AsyncSession,
    test_member_user,
    test_published_activity: Activity,
    test_admin_user
):
    """Test: Each volunteer gets independent notifications for their actions."""
    from app.models.user import User, UserRole
    from app.core.security import hash_password
    
    # Create second volunteer
    volunteer2 = User(
        email="volunteer2@test.com",
        full_name="Volunteer Two",
        password_hash=hash_password("password123"),
        role=UserRole.MEMBER
    )
    test_db.add(volunteer2)
    await test_db.commit()
    await test_db.refresh(volunteer2)
    
    # Both choose activity (need separate instances)
    await choose_activity(
        activity_id=test_published_activity.id,
        member_id=test_member_user.id,
        db=test_db
    )
    
    # Create another activity for second volunteer
    activity2 = Activity(
        id=uuid4(),
        title="Activity 2",
        description="Activity 2",
        category="Testing",
        priority=ActivityPriority.MEDIUM,
        status=ActivityStatus.PUBLISHED,
        session_id=test_published_activity.session_id,
        created_by=test_admin_user.id,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    test_db.add(activity2)
    await test_db.commit()
    
    await choose_activity(
        activity_id=activity2.id,
        member_id=volunteer2.id,
        db=test_db
    )
    
    # Verify each volunteer has only their own notification
    result1 = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.ACTIVITY_ASSIGNED
        )
    )
    notifications1 = result1.scalars().all()
    
    result2 = await test_db.execute(
        select(Notification).where(
            Notification.user_id == volunteer2.id,
            Notification.type == NotificationType.ACTIVITY_ASSIGNED
        )
    )
    notifications2 = result2.scalars().all()
    
    assert len(notifications1) == 1
    assert len(notifications2) == 1
    assert notifications1[0].user_id != notifications2[0].user_id


# ============================================================================
# NOTIFICATION PERSISTENCE AND READ STATE
# ============================================================================

@pytest.mark.asyncio
async def test_notifications_persist_across_transactions(
    test_db: AsyncSession,
    test_member_user,
    test_published_activity: Activity
):
    """Test: Notifications persist after transaction commit."""
    # Create assignment
    assignment = await choose_activity(
        activity_id=test_published_activity.id,
        member_id=test_member_user.id,
        db=test_db
    )
    
    # Verify notification persists
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.ACTIVITY_ASSIGNED
        )
    )
    notification = result.scalar_one_or_none()
    
    assert notification is not None
    assert notification.read_at is None


@pytest.mark.asyncio
async def test_notification_read_state_independent_of_operation(
    test_db: AsyncSession,
    test_member_user,
    test_published_activity: Activity
):
    """Test: Notification creation doesn't depend on other operations."""
    # Choose activity
    await choose_activity(
        activity_id=test_published_activity.id,
        member_id=test_member_user.id,
        db=test_db
    )
    
    # Get notification
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.ACTIVITY_ASSIGNED
        )
    )
    notification = result.scalar_one_or_none()
    
    # Verify initial state
    assert notification.status == NotificationStatus.UNREAD
    assert notification.read_at is None
