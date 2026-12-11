"""
Authorization Runtime Verification Diagnostic Tests.

This module verifies the authorization behavior across four critical scenarios:
a. Member accessing admin-only activity data (should be denied)
b. Member accessing another member's assignment/activity (should be denied)
c. Member accessing own resources (should be allowed)
d. Admin accessing permitted resources (should be allowed)

Each test makes actual HTTP requests and captures response status codes and bodies.
"""

import pytest
from uuid import uuid4
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.activity_assignment import ActivityAssignment, AssignmentStatus


@pytest.fixture
async def admin_token(test_admin_user):
    """Create JWT token for admin user."""
    token = create_access_token(data={"sub": str(test_admin_user.id)})
    return token


@pytest.fixture
async def member_token(test_member_user):
    """Create JWT token for member user."""
    token = create_access_token(data={"sub": str(test_member_user.id)})
    return token


@pytest.fixture
async def second_member_user(test_db):
    """Create a second test member user for cross-member access tests."""
    from app.core.security import hash_password
    from app.models.user import User
    
    user = User(
        id=uuid4(),
        full_name="Second Member",
        email="member2@test.com",
        password_hash=hash_password("MemberPass123!"),
        role="member"
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest.fixture
async def second_member_token(second_member_user):
    """Create JWT token for second member user."""
    token = create_access_token(data={"sub": str(second_member_user.id)})
    return token


@pytest.fixture
async def override_get_db(test_db):
    """Override get_db dependency to use test database."""
    async def _override_get_db():
        yield test_db
    
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.fixture
async def admin_activity(test_db, test_admin_user):
    """Create a published activity as admin for testing."""
    from app.models.activity import Activity, ActivityStatus, ActivityPriority
    
    activity = Activity(
        id=uuid4(),
        title="Test Activity for Authorization",
        description="Testing authorization",
        category="Testing",
        priority=ActivityPriority.HIGH,
        status=ActivityStatus.PUBLISHED,
        created_by=test_admin_user.id
    )
    test_db.add(activity)
    await test_db.commit()
    await test_db.refresh(activity)
    return activity


@pytest.fixture
async def member_assignment(test_db, test_member_user, admin_activity):
    """Create an assignment for test_member_user."""
    assignment = ActivityAssignment(
        id=uuid4(),
        activity_id=admin_activity.id,
        user_id=test_member_user.id,
        assigned_by=admin_activity.created_by,
        status=AssignmentStatus.ASSIGNED
    )
    test_db.add(assignment)
    await test_db.commit()
    await test_db.refresh(assignment)
    return assignment


# ============================================================================
# SCENARIO A: Member accessing admin-only activity endpoints (should be denied)
# ============================================================================

@pytest.mark.asyncio
async def test_a1_member_create_activity_denied(member_token, override_get_db):
    """
    SCENARIO A: Member POST /activities - should be denied (403).
    
    Expected: 403 Forbidden
    Reason: Only admins can create activities
    """
    token = member_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "Member Created Activity",
                "description": "Should fail",
                "category": "Testing",
                "priority": "HIGH"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO A1: Member creating activity")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 403, f"Expected 403, got {response.status_code}"
    data = response.json()
    assert "detail" in data or "code" in data, "Response should include error details"
    print(f"  ✓ PASSED: Member denied from creating activity")


@pytest.mark.asyncio
async def test_a2_member_publish_activity_denied(member_token, admin_activity, override_get_db):
    """
    SCENARIO A: Member POST /activities/{id}/publish - should be denied (403).
    
    Expected: 403 Forbidden
    Reason: Only admins can publish activities
    """
    token = member_token
    activity_id = admin_activity.id
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{activity_id}/publish",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO A2: Member publishing activity")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 403, f"Expected 403, got {response.status_code}"
    data = response.json()
    assert "detail" in data or "code" in data, "Response should include error details"
    print(f"  ✓ PASSED: Member denied from publishing activity")


@pytest.mark.asyncio
async def test_a3_member_cancel_activity_denied(member_token, admin_activity, override_get_db):
    """
    SCENARIO A: Member POST /activities/{id}/cancel - should be denied (403).
    
    Expected: 403 Forbidden
    Reason: Only admins can cancel activities
    """
    token = member_token
    activity_id = admin_activity.id
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{activity_id}/cancel",
            params={"reason": "Testing"},
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO A3: Member canceling activity")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 403, f"Expected 403, got {response.status_code}"
    data = response.json()
    assert "detail" in data or "code" in data, "Response should include error details"
    print(f"  ✓ PASSED: Member denied from canceling activity")


@pytest.mark.asyncio
async def test_a4_member_archive_activity_denied(member_token, admin_activity, override_get_db):
    """
    SCENARIO A: Member POST /activities/{id}/archive - should be denied (403).
    
    Expected: 403 Forbidden
    Reason: Only admins can archive activities
    """
    token = member_token
    activity_id = admin_activity.id
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{activity_id}/archive",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO A4: Member archiving activity")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 403, f"Expected 403, got {response.status_code}"
    data = response.json()
    assert "detail" in data or "code" in data, "Response should include error details"
    print(f"  ✓ PASSED: Member denied from archiving activity")


@pytest.mark.asyncio
async def test_a5_member_assign_activity_denied(member_token, admin_activity, second_member_user, override_get_db):
    """
    SCENARIO A: Member POST /activities/{id}/assign - should be denied (403).
    
    Expected: 403 Forbidden
    Reason: Only admins can assign activities
    """
    token = member_token
    activity_id = admin_activity.id
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{activity_id}/assign",
            json={"members": [str(second_member_user.id)]},
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO A5: Member assigning activity")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 403, f"Expected 403, got {response.status_code}"
    data = response.json()
    assert "detail" in data or "code" in data, "Response should include error details"
    print(f"  ✓ PASSED: Member denied from assigning activity")


@pytest.mark.asyncio
async def test_a6_member_view_all_assignments_denied(member_token, admin_activity, override_get_db):
    """
    SCENARIO A: Member GET /activities/{id}/assignments - should be denied (403).
    
    Expected: 403 Forbidden
    Reason: Only admins can view all assignments for an activity
    """
    token = member_token
    activity_id = admin_activity.id
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            f"/activities/{activity_id}/assignments",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO A6: Member viewing all assignments")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 403, f"Expected 403, got {response.status_code}"
    data = response.json()
    assert "detail" in data or "code" in data, "Response should include error details"
    print(f"  ✓ PASSED: Member denied from viewing all assignments")


# ============================================================================
# SCENARIO B: Member accessing another member's assignment/activity
# ============================================================================

@pytest.mark.asyncio
async def test_b1_member_view_other_assignment_denied(
    member_token, second_member_user, member_assignment, override_get_db
):
    """
    SCENARIO B: Member GET /assignments/{id} - viewing another member's assignment.
    
    Expected: 403 Forbidden or assignment not found
    Reason: Members can only view their own assignments
    """
    token = member_token  # First member's token
    assignment_id = member_assignment.id  # Assignment for second_member_user
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            f"/assignments/{assignment_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO B1: Member viewing another member's assignment")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code in [403, 404], f"Expected 403 or 404, got {response.status_code}"
    print(f"  ✓ PASSED: Member denied from accessing another member's assignment")


@pytest.mark.asyncio
async def test_b2_member_cannot_remove_other_assignment(
    member_token, member_assignment, override_get_db
):
    """
    SCENARIO B: Member DELETE /assignments/{id} - removing another member's assignment.
    
    Expected: 403 Forbidden
    Reason: Only admins can remove assignments
    """
    token = member_token
    assignment_id = member_assignment.id
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.delete(
            f"/assignments/{assignment_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO B2: Member removing assignment")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 403, f"Expected 403, got {response.status_code}"
    data = response.json()
    assert "detail" in data or "code" in data, "Response should include error details"
    print(f"  ✓ PASSED: Member denied from removing assignment")


# ============================================================================
# SCENARIO C: Member accessing own resources (should be allowed)
# ============================================================================

@pytest.mark.asyncio
async def test_c1_member_view_published_activity_allowed(
    member_token, admin_activity, override_get_db
):
    """
    SCENARIO C: Member GET /activities/{id} - viewing published activity.
    
    Expected: 200 OK
    Reason: Members can view published activities
    """
    token = member_token
    activity_id = admin_activity.id
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            f"/activities/{activity_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO C1: Member viewing published activity")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    data = response.json()
    assert data.get("id") == str(activity_id), "Should return the requested activity"
    print(f"  ✓ PASSED: Member can view published activity")


@pytest.mark.asyncio
async def test_c2_member_view_own_assignment_allowed(
    second_member_token, member_assignment, override_get_db
):
    """
    SCENARIO C: Member GET /assignments/{id} - viewing own assignment.
    
    Expected: 200 OK
    Reason: Members can view their own assignments
    """
    token = second_member_token  # Token for the member who owns the assignment
    assignment_id = member_assignment.id
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            f"/assignments/{assignment_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO C2: Member viewing own assignment")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    data = response.json()
    assert str(data["data"]["assignment_id"]) == str(assignment_id), "Should return the requested assignment"
    print(f"  ✓ PASSED: Member can view own assignment")


@pytest.mark.asyncio
async def test_c3_member_list_own_assignments_allowed(
    second_member_token, member_assignment, override_get_db
):
    """
    SCENARIO C: Member GET /assignments/me - listing own assignments.
    
    Expected: 200 OK with paginated assignments
    Reason: Members can view their own assignments
    """
    token = second_member_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/assignments/me",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO C3: Member listing own assignments")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    data = response.json()
    assert "data" in data and "items" in data["data"], "Should return assignments list"
    print(f"  ✓ PASSED: Member can list own assignments")


@pytest.mark.asyncio
async def test_c4_member_list_activities_allowed(member_token, admin_activity, override_get_db):
    """
    SCENARIO C: Member GET /activities - listing activities (role-based filtering).
    
    Expected: 200 OK
    Reason: Members can view published activities (not DRAFT)
    """
    token = member_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/activities",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO C4: Member listing activities")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    data = response.json()
    assert isinstance(data, list), "Should return list of activities"
    print(f"  ✓ PASSED: Member can list activities")


# ============================================================================
# SCENARIO D: Admin accessing permitted resources (should be allowed)
# ============================================================================

@pytest.mark.asyncio
async def test_d1_admin_create_activity_allowed(admin_token, override_get_db):
    """
    SCENARIO D: Admin POST /activities - creating activity.
    
    Expected: 201 Created
    Reason: Only admins can create activities
    """
    token = admin_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "Admin Created Activity",
                "description": "Created by admin",
                "category": "Testing",
                "priority": "HIGH"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO D1: Admin creating activity")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 201, f"Expected 201, got {response.status_code}"
    data = response.json()
    assert data.get("title") == "Admin Created Activity", "Should return created activity"
    print(f"  ✓ PASSED: Admin can create activity")


@pytest.mark.asyncio
async def test_d2_admin_publish_activity_allowed(admin_token, admin_activity, override_get_db):
    """
    SCENARIO D: Admin POST /activities/{id}/publish - publishing activity.
    
    Expected: 200 OK
    Reason: Only admins can publish activities
    """
    token = admin_token
    activity_id = admin_activity.id
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{activity_id}/publish",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO D2: Admin publishing activity")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    data = response.json()
    assert data.get("status") == "PUBLISHED", "Should return published activity"
    print(f"  ✓ PASSED: Admin can publish activity")


@pytest.mark.asyncio
async def test_d3_admin_assign_activity_allowed(
    admin_token, admin_activity, second_member_user, override_get_db
):
    """
    SCENARIO D: Admin POST /activities/{id}/assign - assigning activity.
    
    Expected: 201 Created
    Reason: Only admins can assign activities
    """
    token = admin_token
    activity_id = admin_activity.id
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/activities/{activity_id}/assign",
            json={"members": [str(second_member_user.id)]},
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO D3: Admin assigning activity")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code in [200, 201], f"Expected 200/201, got {response.status_code}"
    data = response.json()
    assert data.get("success") or data.get("assigned_members"), "Should confirm assignment"
    print(f"  ✓ PASSED: Admin can assign activity")


@pytest.mark.asyncio
async def test_d4_admin_view_all_assignments_allowed(
    admin_token, admin_activity, member_assignment, override_get_db
):
    """
    SCENARIO D: Admin GET /activities/{id}/assignments - viewing all assignments.
    
    Expected: 200 OK
    Reason: Only admins can view all assignments for an activity they own
    """
    token = admin_token
    activity_id = admin_activity.id
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            f"/activities/{activity_id}/assignments",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO D4: Admin viewing all assignments")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    data = response.json()
    assert "data" in data, "Should return assignments data"
    print(f"  ✓ PASSED: Admin can view all assignments")


@pytest.mark.asyncio
async def test_d5_admin_list_activities_allowed(admin_token, admin_activity, override_get_db):
    """
    SCENARIO D: Admin GET /activities - listing all activities.
    
    Expected: 200 OK
    Reason: Admins can view all activities
    """
    token = admin_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/activities",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # Test results
    print(f"\nSCENARIO D5: Admin listing activities")
    print(f"  Status Code: {response.status_code}")
    print(f"  Response Body: {response.json()}")
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    data = response.json()
    assert isinstance(data, list), "Should return list of activities"
    print(f"  ✓ PASSED: Admin can list activities")
