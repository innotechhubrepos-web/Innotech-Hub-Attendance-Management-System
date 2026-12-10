"""Tests for assignment source tracking feature."""

import pytest
from uuid import uuid4

from app.models.activity_assignment import ActivityAssignment, AssignmentSource, AssignmentStatus


@pytest.mark.asyncio
async def test_assignment_source_enum_exists():
    """Verify AssignmentSource enum has correct values."""
    assert AssignmentSource.ADMIN_ASSIGNED.value == "ADMIN_ASSIGNED"
    assert AssignmentSource.VOLUNTEER_SELECTED.value == "VOLUNTEER_SELECTED"


@pytest.mark.asyncio
async def test_assignment_source_default_is_admin_assigned():
    """Test that source defaults to ADMIN_ASSIGNED if not specified."""
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=uuid4(),
        user_id=uuid4(),
        assigned_by=uuid4(),
        status=AssignmentStatus.ASSIGNED,
        # Intentionally not setting source
    )
    
    # The model default should apply
    assert assignment.source == AssignmentSource.ADMIN_ASSIGNED


@pytest.mark.asyncio
async def test_create_admin_assigned_with_assigned_by():
    """Test creating an ADMIN_ASSIGNED assignment with assigned_by set."""
    admin_id = uuid4()
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=uuid4(),
        user_id=uuid4(),
        assigned_by=admin_id,
        source=AssignmentSource.ADMIN_ASSIGNED,
        status=AssignmentStatus.ASSIGNED,
    )
    
    # Verify
    assert assignment.source == AssignmentSource.ADMIN_ASSIGNED
    assert assignment.assigned_by == admin_id


@pytest.mark.asyncio
async def test_create_volunteer_selected_with_null_assigned_by():
    """Test creating a VOLUNTEER_SELECTED assignment with assigned_by=NULL."""
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=uuid4(),
        user_id=uuid4(),
        assigned_by=None,
        source=AssignmentSource.VOLUNTEER_SELECTED,
        status=AssignmentStatus.ASSIGNED,
    )
    
    # Verify
    assert assignment.source == AssignmentSource.VOLUNTEER_SELECTED
    assert assignment.assigned_by is None


@pytest.mark.asyncio
async def test_assigned_by_nullable():
    """Test that assigned_by can be None for VOLUNTEER_SELECTED."""
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=uuid4(),
        user_id=uuid4(),
        assigned_by=None,
        source=AssignmentSource.VOLUNTEER_SELECTED,
        status=AssignmentStatus.ASSIGNED,
    )
    
    assert assignment.assigned_by is None


@pytest.mark.asyncio
async def test_assignment_source_independent_from_assigned_by():
    """Test that source and assigned_by are independent fields."""
    # Test 1: ADMIN_ASSIGNED must have assigned_by
    admin_id = uuid4()
    admin_assigned = ActivityAssignment(
        id=uuid4(),
        activity_id=uuid4(),
        user_id=uuid4(),
        assigned_by=admin_id,
        source=AssignmentSource.ADMIN_ASSIGNED,
        status=AssignmentStatus.ASSIGNED,
    )
    assert admin_assigned.source == AssignmentSource.ADMIN_ASSIGNED
    assert admin_assigned.assigned_by is not None
    
    # Test 2: VOLUNTEER_SELECTED can have null assigned_by
    volunteer_selected = ActivityAssignment(
        id=uuid4(),
        activity_id=uuid4(),
        user_id=uuid4(),
        assigned_by=None,
        source=AssignmentSource.VOLUNTEER_SELECTED,
        status=AssignmentStatus.ASSIGNED,
    )
    assert volunteer_selected.source == AssignmentSource.VOLUNTEER_SELECTED
    assert volunteer_selected.assigned_by is None
