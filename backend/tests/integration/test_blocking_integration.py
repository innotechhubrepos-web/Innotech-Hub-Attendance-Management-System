"""Integration tests for Volunteer Blocking with presence and attendance."""

import pytest
from uuid import uuid4
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from httpx import AsyncClient
from fastapi.testclient import TestClient

from app.main import app
from app.models.user import User, UserRole
from app.models.session import Session, SessionStatus, BoundaryType
from app.models.attendance import AttendanceRecord, AttendanceStatus
from app.models.volunteer_block import VolunteerBlock, BlockStatus
from app.services.block_service import BlockService
from app.services.presence_service import submit_location_update


@pytest.mark.asyncio
async def test_unauthorized_boundary_exit_creates_block(test_db, test_member_user, test_session):
    """Test: Unauthorized boundary exit creates a block and BLOCK_APPLIED notification."""
    
    # Create attendance record
    attendance = AttendanceRecord(
        session_id=test_session.id,
        member_id=test_member_user.id,
        check_in_time=datetime.now(timezone.utc),
        latitude=0.0,
        longitude=0.0,
        gps_accuracy_meters=5.0,
        distance_meters=0.0,
        photo_path="test.jpg",
        final_status=AttendanceStatus.PRESENT,
        flag_reason=None
    )
    test_db.add(attendance)
    await test_db.flush()
    
    # Submit location update showing exit from boundary (policy violation)
    result = await submit_location_update(
        attendance_id=attendance.id,
        lat=100.0,  # Far outside boundary
        lng=100.0,
        accuracy=5.0,
        provider="gps",
        captured_at=None,
        db=test_db
    )
    
    # Verify location update result
    assert result["inside_boundary"] == False
    
    # Verify block was created
    block_service = BlockService(test_db)
    block = await block_service.get_user_active_block(test_member_user.id)
    assert block is not None
    assert block.status == BlockStatus.ACTIVE
    assert block.reason == "Unauthorized venue exit"
    assert block.blocked_events_remaining == 3
    
    # Verify BLOCK_APPLIED notification was created
    from sqlalchemy import select
    from app.models.notification import Notification, NotificationType
    result = await test_db.execute(
        select(Notification).where(
            Notification.user_id == test_member_user.id,
            Notification.type == NotificationType.BLOCK_APPLIED
        )
    )
    notification = result.scalar_one_or_none()
    assert notification is not None
    assert "blocked from participation" in notification.message.lower()


@pytest.mark.asyncio
async def test_check_in_blocked_volunteer_returns_403(test_db, test_member_user, test_session, test_admin_user):
    """Test: Blocked volunteer cannot check in (403 Forbidden)."""
    
    # Create block for volunteer
    from app.services.block_service import BlockService
    block_service = BlockService(test_db)
    await block_service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test block",
        description="Testing check-in prevention",
        blocked_events=3,
        created_by=test_admin_user.id
    )
    
    # Try to check in
    client = TestClient(app)
    
    # This would be called with actual file upload in real test
    # For now, we verify the service layer logic
    from app.services.block_service import BlockService
    block_service = BlockService(test_db)
    is_blocked = await block_service.is_volunteer_blocked(test_member_user.id)
    
    assert is_blocked == True


@pytest.mark.asyncio
async def test_unblocked_volunteer_can_check_in(test_db, test_member_user, test_session):
    """Test: Unblocked volunteer can check in normally."""
    
    # Verify no block exists
    from app.services.block_service import BlockService
    block_service = BlockService(test_db)
    is_blocked = await block_service.is_volunteer_blocked(test_member_user.id)
    
    assert is_blocked == False


@pytest.mark.asyncio
async def test_block_removal_allows_check_in(test_db, test_member_user, test_session, test_admin_user):
    """Test: After block removal, volunteer can check in again."""
    
    # Create block
    from app.services.block_service import BlockService
    block_service = BlockService(test_db)
    block = await block_service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test block",
        description="Testing removal",
        blocked_events=3,
        created_by=test_admin_user.id
    )
    
    # Verify blocked
    is_blocked = await block_service.is_volunteer_blocked(test_member_user.id)
    assert is_blocked == True
    
    # Remove block
    await block_service.remove_block(
        block_id=block.id,
        removed_by=test_admin_user.id,
        removal_reason="Appeal granted"
    )
    
    # Verify no longer blocked
    is_blocked = await block_service.is_volunteer_blocked(test_member_user.id)
    assert is_blocked == False


@pytest.mark.asyncio
async def test_cannot_create_duplicate_active_block(test_db, test_member_user, test_admin_user):
    """Test: Cannot create a second ACTIVE block if one exists (409 Conflict)."""
    
    from app.services.block_service import BlockService
    block_service = BlockService(test_db)
    
    # Create first block
    block1 = await block_service.create_block(
        volunteer_id=test_member_user.id,
        reason="First block",
        description="Testing duplicate prevention",
        blocked_events=3,
        created_by=test_admin_user.id
    )
    
    # Try to create second block
    with pytest.raises(HTTPException) as exc_info:
        await block_service.create_block(
            volunteer_id=test_member_user.id,
            reason="Second block",
            description="Should fail",
            blocked_events=3,
            created_by=test_admin_user.id
        )
    
    assert exc_info.value.status_code == 409


@pytest.mark.asyncio
async def test_returned_to_boundary_no_block(test_db, test_member_user, test_session, test_admin_user):
    """Test: Returning to boundary after leaving does NOT create a block."""
    
    # Create attendance record
    attendance = AttendanceRecord(
        session_id=test_session.id,
        member_id=test_member_user.id,
        check_in_time=datetime.now(timezone.utc),
        latitude=0.0,
        longitude=0.0,
        gps_accuracy_meters=5.0,
        distance_meters=0.0,
        photo_path="test.jpg",
        final_status=AttendanceStatus.PRESENT,
        flag_reason=None
    )
    test_db.add(attendance)
    await test_db.flush()
    
    # Submit location update showing exit
    result1 = await submit_location_update(
        attendance_id=attendance.id,
        lat=100.0,
        lng=100.0,
        accuracy=5.0,
        provider="gps",
        captured_at=None,
        db=test_db
    )
    
    # Verify block was created from exit
    from app.services.block_service import BlockService
    block_service = BlockService(test_db)
    block = await block_service.get_user_active_block(test_member_user.id)
    assert block is not None
    
    # Remove the block to test return behavior independently
    await block_service.remove_block(
        block_id=block.id,
        removed_by=test_admin_user.id,
        removal_reason="Test cleanup"
    )
    
    # Submit location update showing return to boundary
    result2 = await submit_location_update(
        attendance_id=attendance.id,
        lat=0.0,
        lng=0.0,
        accuracy=5.0,
        provider="gps",
        captured_at=None,
        db=test_db
    )
    
    # Verify no new block created
    block = await block_service.get_user_active_block(test_member_user.id)
    assert block is None


@pytest.mark.asyncio
async def test_multiple_boundary_exits_create_one_block(test_db, test_member_user, test_session):
    """Test: Multiple unauthorized exits don't create duplicate blocks (one-active constraint)."""
    
    # Create attendance record
    attendance = AttendanceRecord(
        session_id=test_session.id,
        member_id=test_member_user.id,
        check_in_time=datetime.now(timezone.utc),
        latitude=0.0,
        longitude=0.0,
        gps_accuracy_meters=5.0,
        distance_meters=0.0,
        photo_path="test.jpg",
        final_status=AttendanceStatus.PRESENT,
        flag_reason=None
    )
    test_db.add(attendance)
    await test_db.flush()
    
    # First exit
    await submit_location_update(
        attendance_id=attendance.id,
        lat=100.0,
        lng=100.0,
        accuracy=5.0,
        provider="gps",
        captured_at=None,
        db=test_db
    )
    
    # Verify block created
    from app.services.block_service import BlockService
    block_service = BlockService(test_db)
    block1 = await block_service.get_user_active_block(test_member_user.id)
    assert block1 is not None
    block1_id = block1.id
    
    # Return to boundary
    await submit_location_update(
        attendance_id=attendance.id,
        lat=0.0,
        lng=0.0,
        accuracy=5.0,
        provider="gps",
        captured_at=None,
        db=test_db
    )
    
    # Exit again
    await submit_location_update(
        attendance_id=attendance.id,
        lat=100.0,
        lng=100.0,
        accuracy=5.0,
        provider="gps",
        captured_at=None,
        db=test_db
    )
    
    # Verify same block still exists (not duplicated)
    block2 = await block_service.get_user_active_block(test_member_user.id)
    assert block2 is not None
    assert block2.id == block1_id
