"""Integration tests for blocks API endpoints."""

import pytest
from uuid import uuid4
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.volunteer_block import BlockStatus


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
# GET /blocks/me Tests
# ============================================================================

@pytest.mark.asyncio
async def test_get_my_block_status_no_block(member_token, override_get_db):
    """Test GET /blocks/me - Member with no active block."""
    token = member_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/blocks/me",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["status"] is None
    assert data["data"]["blocked_events_remaining"] is None


@pytest.mark.asyncio
async def test_get_my_block_status_with_active_block(test_member_user, test_admin_user, member_token, admin_token, override_get_db, test_db):
    """Test GET /blocks/me - Member with active block."""
    from app.services.block_service import BlockService
    
    service = BlockService(test_db)
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Unauthorized venue exit",
        blocked_events=2,
        created_by=test_admin_user.id
    )
    
    token = member_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/blocks/me",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["status"] == "ACTIVE"
    assert data["data"]["blocked_events_remaining"] == 2
    assert data["data"]["reason"] == "Unauthorized venue exit"


@pytest.mark.asyncio
async def test_get_my_block_requires_auth(override_get_db):
    """Test GET /blocks/me - Requires authentication."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/blocks/me")
    
    assert response.status_code == 403  # Security middleware returns 403 for missing credentials


# ============================================================================
# GET /blocks Tests
# ============================================================================

@pytest.mark.asyncio
async def test_list_blocks_admin_only(member_token, override_get_db):
    """Test GET /blocks - Member role rejected (admin only)."""
    token = member_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/blocks",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_list_blocks_empty(admin_token, override_get_db):
    """Test GET /blocks - Empty list."""
    token = admin_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/blocks",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"] == []


@pytest.mark.asyncio
async def test_list_blocks_with_data(test_member_user, test_admin_user, admin_token, override_get_db, test_db):
    """Test GET /blocks - List with blocks."""
    from app.services.block_service import BlockService
    
    service = BlockService(test_db)
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    token = admin_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/blocks",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert len(data["data"]) == 1
    assert data["data"][0]["status"] == "ACTIVE"


@pytest.mark.asyncio
async def test_list_blocks_filter_by_status(test_member_user, test_admin_user, admin_token, override_get_db, test_db):
    """Test GET /blocks - Filter by status."""
    from app.services.block_service import BlockService
    
    service = BlockService(test_db)
    block1 = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Violation 1",
        created_by=test_admin_user.id
    )
    
    # Can't create another active for same user, need different user
    from app.models.user import User
    user2 = User(
        id=uuid4(),
        full_name="Test User 2",
        email="test2@test.com",
        password_hash="hash",
        role="member"
    )
    test_db.add(user2)
    await test_db.commit()
    
    block2 = await service.create_block(
        volunteer_id=user2.id,
        reason="Violation 2",
        created_by=test_admin_user.id
    )
    
    # Remove one
    await service.remove_block(
        block_id=block2.id,
        removed_by=test_admin_user.id,
        removal_reason="Test"
    )
    
    token = admin_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Get ACTIVE blocks
        response = await client.get(
            "/blocks?status=ACTIVE",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) == 1
        assert data["data"][0]["status"] == "ACTIVE"
        
        # Get REMOVED blocks
        response = await client.get(
            "/blocks?status=REMOVED",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) == 1
        assert data["data"][0]["status"] == "REMOVED"


# ============================================================================
# GET /blocks/{blockId} Tests
# ============================================================================

@pytest.mark.asyncio
async def test_get_block_success(test_member_user, test_admin_user, admin_token, override_get_db, test_db):
    """Test GET /blocks/{blockId} - Get block details."""
    from app.services.block_service import BlockService
    
    service = BlockService(test_db)
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    token = admin_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            f"/blocks/{block.id}",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["id"] == str(block.id)
    assert data["data"]["status"] == "ACTIVE"


@pytest.mark.asyncio
async def test_get_block_not_found(admin_token, override_get_db):
    """Test GET /blocks/{blockId} - 404 for non-existent block."""
    token = admin_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            f"/blocks/{uuid4()}",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 404
    data = response.json()
    assert data["detail"]["code"] == "BLOCK_NOT_FOUND"


# ============================================================================
# POST /blocks/{blockId}/remove Tests
# ============================================================================

@pytest.mark.asyncio
async def test_remove_block_success(test_member_user, test_admin_user, admin_token, override_get_db, test_db):
    """Test POST /blocks/{blockId}/remove - Remove block successfully."""
    from app.services.block_service import BlockService
    
    service = BlockService(test_db)
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    token = admin_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/blocks/{block.id}/remove",
            json={"reason": "Administrative review completed"},
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "block removed successfully" in data["message"].lower()


@pytest.mark.asyncio
async def test_remove_block_not_found(admin_token, override_get_db):
    """Test POST /blocks/{blockId}/remove - 404 for non-existent block."""
    token = admin_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/blocks/{uuid4()}/remove",
            json={"reason": "Test"},
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_remove_block_requires_admin(member_token, test_member_user, test_admin_user, override_get_db, test_db):
    """Test POST /blocks/{blockId}/remove - Member role rejected."""
    from app.services.block_service import BlockService
    
    service = BlockService(test_db)
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    token = member_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            f"/blocks/{block.id}/remove",
            json={"reason": "Test"},
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_remove_block_already_removed(test_member_user, test_admin_user, admin_token, override_get_db, test_db):
    """Test POST /blocks/{blockId}/remove - 409 when removing already-removed block."""
    from app.services.block_service import BlockService
    
    service = BlockService(test_db)
    block = await service.create_block(
        volunteer_id=test_member_user.id,
        reason="Test violation",
        created_by=test_admin_user.id
    )
    
    # Remove it
    await service.remove_block(
        block_id=block.id,
        removed_by=test_admin_user.id,
        removal_reason="First removal"
    )
    
    token = admin_token
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Try to remove again
        response = await client.post(
            f"/blocks/{block.id}/remove",
            json={"reason": "Second removal"},
            headers={"Authorization": f"Bearer {token}"}
        )
    
    assert response.status_code == 409
    data = response.json()
    assert data["detail"]["code"] == "BLOCK_NOT_ACTIVE"
