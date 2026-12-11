"""Tests for M21 Audit Log Service."""

import pytest
from uuid import uuid4
from datetime import datetime, timezone

from app.services.audit_log_service import (
    record_event,
    get_audit_history,
    get_entity_history,
    get_admin_action_history,
    preserve_immutable_audit_records
)
from app.models.activity_history import HistoryCategory, ActivityType


@pytest.mark.asyncio
async def test_record_event_with_m21_fields(test_db, test_member_user, test_admin_user):
    """Test recording audit event with M21 enhancement fields."""
    # Record an event with before/after values
    record = await record_event(
        db=test_db,
        user_id=test_member_user.id,
        category=HistoryCategory.ADMIN,
        activity_type=ActivityType.PROFILE_UPDATED,
        title="Profile Updated",
        description="Admin updated member profile",
        previous_values={"name": "Old Name", "blocked": False},
        new_values={"name": "New Name", "blocked": False},
        actor_id=test_admin_user.id,
        retention_days=365
    )
    
    assert record.id is not None
    assert record.user_id == test_member_user.id
    assert record.actor_id == test_admin_user.id
    assert record.previous_values == {"name": "Old Name", "blocked": False}
    assert record.new_values == {"name": "New Name", "blocked": False}
    assert record.retention_days == 365


@pytest.mark.asyncio
async def test_get_audit_history(test_db, test_member_user):
    """Test retrieving audit history with filters."""
    # Create some audit records
    await record_event(
        db=test_db,
        user_id=test_member_user.id,
        category=HistoryCategory.ATTENDANCE,
        activity_type=ActivityType.CHECK_IN,
        title="Check-In",
        description="Member checked in"
    )
    
    await record_event(
        db=test_db,
        user_id=test_member_user.id,
        category=HistoryCategory.ATTENDANCE,
        activity_type=ActivityType.CHECK_OUT,
        title="Check-Out",
        description="Member checked out"
    )
    
    # Get history
    records, total = await get_audit_history(
        db=test_db,
        user_id=test_member_user.id,
        category=HistoryCategory.ATTENDANCE
    )
    
    assert total == 2
    assert len(records) == 2
    assert all(r.user_id == test_member_user.id for r in records)
    assert all(r.category == HistoryCategory.ATTENDANCE for r in records)


@pytest.mark.asyncio
async def test_get_audit_history_by_actor(test_db, test_member_user, test_admin_user):
    """Test filtering audit history by actor (who performed action)."""
    # Admin performs action on member
    await record_event(
        db=test_db,
        user_id=test_member_user.id,
        actor_id=test_admin_user.id,
        category=HistoryCategory.ADMIN,
        activity_type=ActivityType.BLOCK_APPLIED,
        title="User Blocked",
        description="Admin blocked user"
    )
    
    # Get admin's actions
    records, total = await get_audit_history(
        db=test_db,
        actor_id=test_admin_user.id
    )
    
    assert total == 1
    assert records[0].user_id == test_member_user.id
    assert records[0].actor_id == test_admin_user.id


@pytest.mark.asyncio
async def test_get_entity_history_for_user(test_db, test_member_user):
    """Test getting complete history for a user entity."""
    # Create multiple events for user
    await record_event(
        db=test_db,
        user_id=test_member_user.id,
        category=HistoryCategory.ADMIN,
        activity_type=ActivityType.PROFILE_UPDATED,
        title="Profile Created",
        description="User profile created",
        new_values={"name": test_member_user.full_name}
    )
    
    await record_event(
        db=test_db,
        user_id=test_member_user.id,
        category=HistoryCategory.ATTENDANCE,
        activity_type=ActivityType.CHECK_IN,
        title="First Check-In",
        description="User first check-in"
    )
    
    # Get entity history
    records, total = await get_entity_history(
        db=test_db,
        entity_type="user",
        entity_id=test_member_user.id
    )
    
    assert total == 2
    assert len(records) == 2


@pytest.mark.asyncio
async def test_get_admin_action_history(test_db, test_member_user, test_admin_user):
    """Test getting history of admin actions on other users."""
    # Admin acts on member
    await record_event(
        db=test_db,
        user_id=test_member_user.id,
        actor_id=test_admin_user.id,
        category=HistoryCategory.ADMIN,
        activity_type=ActivityType.BLOCK_APPLIED,
        title="User Blocked",
        description="Admin blocked user"
    )
    
    # Admin acts on themselves (should not be included)
    await record_event(
        db=test_db,
        user_id=test_admin_user.id,
        actor_id=test_admin_user.id,
        category=HistoryCategory.ADMIN,
        activity_type=ActivityType.PROFILE_UPDATED,
        title="Own Profile Updated",
        description="Admin updated own profile"
    )
    
    # Get admin actions (only actions on others)
    records, total = await get_admin_action_history(
        db=test_db,
        admin_id=test_admin_user.id
    )
    
    assert total == 1
    assert records[0].user_id == test_member_user.id
    assert records[0].actor_id == test_admin_user.id


@pytest.mark.asyncio
async def test_preserve_immutable_audit_records(test_db, test_member_user):
    """Test that audit records are immutable."""
    # Create a record
    record = await record_event(
        db=test_db,
        user_id=test_member_user.id,
        category=HistoryCategory.ATTENDANCE,
        activity_type=ActivityType.CHECK_IN,
        title="Check-In",
        description="Member checked in"
    )
    
    # Verify immutability
    is_immutable = await preserve_immutable_audit_records(test_db, record.id)
    assert is_immutable is True
    
    # Non-existent record
    fake_id = uuid4()
    is_immutable = await preserve_immutable_audit_records(test_db, fake_id)
    assert is_immutable is False


@pytest.mark.asyncio
async def test_audit_event_with_default_actor(test_db, test_member_user):
    """Test that actor_id defaults to user_id when not specified."""
    record = await record_event(
        db=test_db,
        user_id=test_member_user.id,
        category=HistoryCategory.ATTENDANCE,
        activity_type=ActivityType.CHECK_IN,
        title="Check-In",
        description="Member checked in"
        # actor_id not specified
    )
    
    # Should default to user_id
    assert record.actor_id == test_member_user.id
