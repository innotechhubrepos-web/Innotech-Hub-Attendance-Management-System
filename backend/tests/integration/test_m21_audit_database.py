"""Tests for M21 audit logging database extensions."""

import pytest
from app.models.activity_history import ActivityHistory, HistoryCategory, ActivityType


@pytest.mark.asyncio
async def test_activity_history_model_attributes():
    """Verify ActivityHistory model has M21 enhancement attributes defined."""
    # Check model has the new attributes
    assert hasattr(ActivityHistory, 'previous_values')
    assert hasattr(ActivityHistory, 'new_values')
    assert hasattr(ActivityHistory, 'actor_id')
    assert hasattr(ActivityHistory, 'retention_days')


@pytest.mark.asyncio  
async def test_create_audit_record_with_m21_fields(test_db, test_member_user):
    """Test creating audit record with M21 enhancement fields."""
    # Create audit record with M21 fields
    audit = ActivityHistory(
        user_id=test_member_user.id,
        category=HistoryCategory.ADMIN,
        activity_type=ActivityType.PROFILE_UPDATED,
        title="Profile Updated",
        description="Admin updated member profile",
        previous_values={"name": "Old Name", "email": "old@test.com"},
        new_values={"name": "New Name", "email": "new@test.com"},
        actor_id=test_member_user.id,  # Admin would be different user in practice
        retention_days=365
    )
    
    test_db.add(audit)
    await test_db.commit()
    await test_db.refresh(audit)
    
    # Verify M21 fields were saved correctly
    assert audit.previous_values == {"name": "Old Name", "email": "old@test.com"}
    assert audit.new_values == {"name": "New Name", "email": "new@test.com"}
    assert audit.actor_id == test_member_user.id
    assert audit.retention_days == 365
    
    # Verify all other fields still work
    assert audit.user_id == test_member_user.id
    assert audit.category == HistoryCategory.ADMIN
    assert audit.activity_type == ActivityType.PROFILE_UPDATED
    assert audit.title == "Profile Updated"


@pytest.mark.asyncio
async def test_audit_record_without_m21_fields_still_works(test_db, test_member_user):
    """Verify existing audit records without M21 fields still work (backward compatibility)."""
    # Create audit record without M21 fields (like existing code does)
    audit = ActivityHistory(
        user_id=test_member_user.id,
        category=HistoryCategory.ATTENDANCE,
        activity_type=ActivityType.CHECK_IN,
        title="Check-In Recorded",
        description="Member checked in",
        extra_data={"status": "present"}
    )
    
    test_db.add(audit)
    await test_db.commit()
    await test_db.refresh(audit)
    
    # Verify old-style records still work
    assert audit.user_id == test_member_user.id
    assert audit.previous_values is None
    assert audit.new_values is None
    assert audit.actor_id is None
    assert audit.retention_days is None


@pytest.mark.asyncio
async def test_audit_with_actor_different_from_user(test_db, test_member_user, test_admin_user):
    """Test audit record where actor (admin) is different from affected user (member)."""
    # Create audit record where admin updates member's profile
    audit = ActivityHistory(
        user_id=test_member_user.id,  # Member whose profile was updated
        actor_id=test_admin_user.id,  # Admin who performed the update
        category=HistoryCategory.ADMIN,
        activity_type=ActivityType.PROFILE_UPDATED,
        title="Admin Updated Member Profile",
        description=f"Admin {test_admin_user.full_name} updated profile for {test_member_user.full_name}",
        previous_values={"blocked": False},
        new_values={"blocked": True}
    )
    
    test_db.add(audit)
    await test_db.commit()
    await test_db.refresh(audit)
    
    # Verify actor tracking works
    assert audit.user_id == test_member_user.id
    assert audit.actor_id == test_admin_user.id
    assert audit.actor_id != audit.user_id
