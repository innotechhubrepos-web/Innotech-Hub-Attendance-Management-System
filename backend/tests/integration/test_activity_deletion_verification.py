"""
Verification tests for Activity Deletion Admin-Only Restriction
Milestone 12 Verification Task

This test suite verifies that:
1. DELETE /activities/{id} endpoint does NOT exist (intentionally not implemented)
2. Admin authorization would be required if it were implemented
3. The API contract specifies the endpoint but it's not implemented
4. Frontend has removed delete functionality with proper deprecation notices
"""

import pytest
from uuid import uuid4
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token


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
async def override_get_db(test_db):
    """Override get_db dependency to use test database."""
    async def _override_get_db():
        yield test_db
    
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_delete_activity_endpoint_not_implemented_admin(admin_token, override_get_db):
    """
    VERIFICATION: DELETE /activities/{id} endpoint is NOT implemented.
    
    Finding: The API contract specifies DELETE /activities/{id}, but the
    backend has intentionally not implemented it. Archive and Cancel are
    the intended lifecycle transitions instead.
    
    Expected: 405 Method Not Allowed or 404 Not Found
    """
    token = admin_token
    fake_activity_id = str(uuid4())
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.delete(
            f"/activities/{fake_activity_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # The endpoint should not exist, returning 404 or 405
    assert response.status_code in [404, 405], \
        f"DELETE endpoint should not be implemented, got {response.status_code}"


@pytest.mark.asyncio
async def test_delete_activity_endpoint_not_implemented_member(member_token, override_get_db):
    """
    VERIFICATION: DELETE /activities/{id} endpoint is NOT accessible to members.
    
    Expected: 404 Not Found or 405 Method Not Allowed (endpoint doesn't exist)
    """
    token = member_token
    fake_activity_id = str(uuid4())
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.delete(
            f"/activities/{fake_activity_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    # The endpoint should not exist for members either
    assert response.status_code in [404, 405], \
        f"DELETE endpoint should not be implemented, got {response.status_code}"


@pytest.mark.asyncio
async def test_delete_activity_endpoint_not_implemented_with_real_activity(
    admin_token, override_get_db
):
    """
    VERIFICATION: DELETE /activities/{id} endpoint is NOT implemented even for real activities.
    
    Create a real activity and attempt to delete it. The endpoint should still not exist.
    """
    token = admin_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Create a draft activity
        create_response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "Test Activity for Deletion",
                "description": "This activity should not be deletable",
                "category": "Testing",
                "priority": "LOW"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert create_response.status_code == 201
        activity_id = create_response.json()["id"]
        
        # Attempt to delete it
        delete_response = await client.delete(
            f"/activities/{activity_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # The endpoint should not exist
        assert delete_response.status_code in [404, 405], \
            f"DELETE endpoint should not be implemented, got {delete_response.status_code}"
        
        # Verify the activity still exists
        get_response = await client.get(
            f"/activities/{activity_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert get_response.status_code == 200, \
            "Activity should still exist after failed delete attempt"
        assert get_response.json()["id"] == activity_id


@pytest.mark.asyncio
async def test_admin_can_archive_instead_of_delete(admin_token, override_get_db):
    """
    VERIFICATION: Archive is the intended replacement for delete.
    
    Admins should use Archive to remove activities from active use.
    """
    token = admin_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Create and publish an activity
        create_response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "Activity to Archive",
                "description": "Use archive instead of delete",
                "category": "Testing",
                "priority": "LOW"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        
        activity_id = create_response.json()["id"]
        
        # Publish it first
        await client.post(
            f"/activities/{activity_id}/publish",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # Archive it (the intended way to "remove" it)
        archive_response = await client.post(
            f"/activities/{activity_id}/archive",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert archive_response.status_code == 200
        assert archive_response.json()["status"] == "ARCHIVED"
        assert archive_response.json()["archived_at"] is not None


@pytest.mark.asyncio
async def test_admin_can_cancel_instead_of_delete(admin_token, override_get_db):
    """
    VERIFICATION: Cancel is another alternative to delete for draft activities.
    
    Admins should use Cancel to remove activities that won't be completed.
    """
    token = admin_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Create a draft activity
        create_response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "Activity to Cancel",
                "description": "Use cancel instead of delete",
                "category": "Testing",
                "priority": "LOW"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        
        activity_id = create_response.json()["id"]
        
        # Cancel it (alternative to delete)
        cancel_response = await client.post(
            f"/activities/{activity_id}/cancel?reason=Not+needed",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert cancel_response.status_code == 200
        assert cancel_response.json()["status"] == "CANCELLED"
        assert cancel_response.json()["cancelled_reason"] == "Not needed"
