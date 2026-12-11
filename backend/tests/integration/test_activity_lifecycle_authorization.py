"""
Integration tests for Activity Lifecycle Authorization.

This module verifies that lifecycle transitions (Publish, Cancel, Archive)
are properly restricted to administrators only.

Verification Task: Lifecycle transitions (Publish, Cancel, Archive) restricted to admin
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


# ============================================================================
# PUBLISH ACTIVITY AUTHORIZATION TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_publish_activity_as_admin_success(admin_token, override_get_db):
    """
    VERIFY: Admin can publish activities.
    Test POST /activities/{id}/publish with admin token succeeds.
    """
    token = admin_token
    
    # Create DRAFT activity
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "Admin Publish Test",
                "description": "Admin can publish",
                "category": "Testing",
                "priority": "HIGH"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        activity_id = create_response.json()["id"]
        
        # Publish it as admin
        response = await client.post(
            f"/activities/{activity_id}/publish",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "PUBLISHED"


@pytest.mark.asyncio
async def test_publish_activity_as_member_forbidden(admin_token, member_token, override_get_db):
    """
    VERIFY: Member CANNOT publish activities (403 Forbidden).
    Test POST /activities/{id}/publish with member token fails.
    """
    admin_tok = admin_token
    member_tok = member_token
    
    # Admin creates DRAFT activity
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "Member Cannot Publish",
                "description": "Should remain draft",
                "category": "Testing",
                "priority": "LOW"
            },
            headers={"Authorization": f"Bearer {admin_tok}"}
        )
        activity_id = create_response.json()["id"]
        assert create_response.json()["status"] == "DRAFT"
        
        # Member tries to publish - should fail with 403
        response = await client.post(
            f"/activities/{activity_id}/publish",
            headers={"Authorization": f"Bearer {member_tok}"}
        )
    
    assert response.status_code == 403
    data = response.json()
    assert data["detail"] == "Admin privileges required"


@pytest.mark.asyncio
async def test_publish_activity_without_auth_fails(admin_token, override_get_db):
    """
    VERIFY: Unauthenticated requests cannot publish activities (401).
    Test POST /activities/{id}/publish without auth token fails.
    """
    token = admin_token
    
    # Create activity as admin
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "No Auth Publish",
                "description": "Cannot publish without auth",
                "category": "Testing",
                "priority": "MEDIUM"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        activity_id = create_response.json()["id"]
        
        # Try to publish without auth header
        response = await client.post(
            f"/activities/{activity_id}/publish"
        )
    
    assert response.status_code == 403  # HTTPBearer returns 403 for missing credentials


# ============================================================================
# CANCEL ACTIVITY AUTHORIZATION TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_cancel_activity_as_admin_success(admin_token, override_get_db):
    """
    VERIFY: Admin can cancel activities.
    Test POST /activities/{id}/cancel with admin token succeeds.
    """
    token = admin_token
    
    # Create DRAFT activity (cancel endpoint doesn't check status in current impl)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "Admin Cancel Test",
                "description": "Admin can cancel",
                "category": "Testing",
                "priority": "HIGH"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        activity_id = create_response.json()["id"]
        
        # Cancel it as admin
        response = await client.post(
            f"/activities/{activity_id}/cancel?reason=Admin+testing",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "CANCELLED"
    assert data["cancelled_reason"] == "Admin testing"


@pytest.mark.asyncio
async def test_cancel_activity_as_member_forbidden(admin_token, member_token, override_get_db):
    """
    VERIFY: Member CANNOT cancel activities (403 Forbidden).
    Test POST /activities/{id}/cancel with member token fails.
    """
    admin_tok = admin_token
    member_tok = member_token
    
    # Admin creates activity
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "Member Cannot Cancel",
                "description": "Should not be cancelled by member",
                "category": "Testing",
                "priority": "LOW"
            },
            headers={"Authorization": f"Bearer {admin_tok}"}
        )
        activity_id = create_response.json()["id"]
        
        # Member tries to cancel - should fail with 403
        response = await client.post(
            f"/activities/{activity_id}/cancel?reason=Unauthorized+attempt",
            headers={"Authorization": f"Bearer {member_tok}"}
        )
    
    assert response.status_code == 403
    data = response.json()
    assert data["detail"] == "Admin privileges required"


@pytest.mark.asyncio
async def test_cancel_activity_without_auth_fails(admin_token, override_get_db):
    """
    VERIFY: Unauthenticated requests cannot cancel activities (401/403).
    Test POST /activities/{id}/cancel without auth token fails.
    """
    token = admin_token
    
    # Create activity as admin
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "No Auth Cancel",
                "description": "Cannot cancel without auth",
                "category": "Testing",
                "priority": "MEDIUM"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        activity_id = create_response.json()["id"]
        
        # Try to cancel without auth header
        response = await client.post(
            f"/activities/{activity_id}/cancel?reason=No+auth"
        )
    
    assert response.status_code == 403  # HTTPBearer returns 403 for missing credentials


# ============================================================================
# ARCHIVE ACTIVITY AUTHORIZATION TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_archive_activity_as_admin_success(admin_token, override_get_db):
    """
    VERIFY: Admin can archive activities.
    Test POST /activities/{id}/archive with admin token succeeds.
    """
    token = admin_token
    
    # Create and publish activity (archive requires published status in current impl)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "Admin Archive Test",
                "description": "Admin can archive",
                "category": "Testing",
                "priority": "HIGH"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        activity_id = create_response.json()["id"]
        
        # Publish it first
        await client.post(
            f"/activities/{activity_id}/publish",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # Archive it as admin
        response = await client.post(
            f"/activities/{activity_id}/archive",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ARCHIVED"


@pytest.mark.asyncio
async def test_archive_activity_as_member_forbidden(admin_token, member_token, override_get_db):
    """
    VERIFY: Member CANNOT archive activities (403 Forbidden).
    Test POST /activities/{id}/archive with member token fails.
    """
    admin_tok = admin_token
    member_tok = member_token
    
    # Admin creates and publishes activity
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "Member Cannot Archive",
                "description": "Should not be archived by member",
                "category": "Testing",
                "priority": "LOW"
            },
            headers={"Authorization": f"Bearer {admin_tok}"}
        )
        activity_id = create_response.json()["id"]
        
        # Publish it
        await client.post(
            f"/activities/{activity_id}/publish",
            headers={"Authorization": f"Bearer {admin_tok}"}
        )
        
        # Member tries to archive - should fail with 403
        response = await client.post(
            f"/activities/{activity_id}/archive",
            headers={"Authorization": f"Bearer {member_tok}"}
        )
    
    assert response.status_code == 403
    data = response.json()
    assert data["detail"] == "Admin privileges required"


@pytest.mark.asyncio
async def test_archive_activity_without_auth_fails(admin_token, override_get_db):
    """
    VERIFY: Unauthenticated requests cannot archive activities (401/403).
    Test POST /activities/{id}/archive without auth token fails.
    """
    token = admin_token
    
    # Create and publish activity as admin
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create_response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "No Auth Archive",
                "description": "Cannot archive without auth",
                "category": "Testing",
                "priority": "MEDIUM"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        activity_id = create_response.json()["id"]
        
        # Publish it
        await client.post(
            f"/activities/{activity_id}/publish",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # Try to archive without auth header
        response = await client.post(
            f"/activities/{activity_id}/archive"
        )
    
    assert response.status_code == 403  # HTTPBearer returns 403 for missing credentials


# ============================================================================
# ERROR MESSAGES VERIFICATION
# ============================================================================

@pytest.mark.asyncio
async def test_lifecycle_transition_error_messages_are_user_friendly(admin_token, member_token, override_get_db):
    """
    VERIFY: Error messages are user-friendly (Success Criteria).
    Check that 403 errors for lifecycle transitions return clear messages.
    """
    admin_tok = admin_token
    member_tok = member_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Create activity
        create_response = await client.post(
            "/activities",
            json={
                "session_id": None,
                "title": "Error Message Test",
                "description": "Testing error messages",
                "category": "Testing",
                "priority": "MEDIUM"
            },
            headers={"Authorization": f"Bearer {admin_tok}"}
        )
        activity_id = create_response.json()["id"]
        
        # Test publish error message
        publish_response = await client.post(
            f"/activities/{activity_id}/publish",
            headers={"Authorization": f"Bearer {member_tok}"}
        )
        assert publish_response.status_code == 403
        publish_error = publish_response.json()
        assert "detail" in publish_error
        assert isinstance(publish_error["detail"], str)
        assert len(publish_error["detail"]) > 0
        
        # Test cancel error message
        cancel_response = await client.post(
            f"/activities/{activity_id}/cancel?reason=test",
            headers={"Authorization": f"Bearer {member_tok}"}
        )
        assert cancel_response.status_code == 403
        cancel_error = cancel_response.json()
        assert "detail" in cancel_error
        assert isinstance(cancel_error["detail"], str)
        assert len(cancel_error["detail"]) > 0
        
        # Test archive error message
        archive_response = await client.post(
            f"/activities/{activity_id}/archive",
            headers={"Authorization": f"Bearer {member_tok}"}
        )
        assert archive_response.status_code == 403
        archive_error = archive_response.json()
        assert "detail" in archive_error
        assert isinstance(archive_error["detail"], str)
        assert len(archive_error["detail"]) > 0
