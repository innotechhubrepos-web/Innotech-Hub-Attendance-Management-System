"""
M24 Authentication Security & Background Processing Tests

Tests:
1. Login rate limiting
2. Temporary account locking
3. Administrator account unlock
4. JWT/session revocation
5. All-session revocation
6. Immediate background processing
7. Scheduled background processing
8. Task isolation/failure containment
"""

import pytest
import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, AsyncMock

from httpx import AsyncClient, ASGITransport

from app.main import app
from app.models.user import User
from app.core.security import hash_password, create_access_token
from app.core.config import settings
from app.core.database import get_db
from app.services.background_processing_service import BackgroundProcessingService
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


# Fixtures

@pytest.fixture
async def override_get_db(test_db):
    """Override get_db dependency - creates fresh session per request."""
    # Access the async engine from the session's internal bind attribute
    engine = getattr(test_db, '_async_engine', None) or getattr(test_db, 'bind', None)
    
    if engine is None:
        # Fallback: try to get from get_bind()
        bind = test_db.get_bind()
        if hasattr(bind, '_proxied'):
            # It's an AsyncConnection, get its engine
            engine = bind._proxied.engine if hasattr(bind._proxied, 'engine') else bind._proxied
        else:
            engine = bind
    
    async def _override_get_db():
        # Create a new session for each request (mimics production behavior)
        async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with async_session_maker() as session:
            yield session
            await session.close()
    
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()


# M24 Authentication Security Tests

@pytest.mark.asyncio
async def test_login_rate_limiting(test_db, test_member_user, override_get_db):
    """Test that repeated failed logins trigger rate limiting."""
    max_attempts = settings.MAX_FAILED_LOGIN_ATTEMPTS
    
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        # Attempt multiple failed logins
        for attempt in range(max_attempts):
            response = await client.post("/auth/login", json={
                "email": test_member_user.email,
                "password": "WrongPassword"
            })
            assert response.status_code == 401
            
            # Check remaining attempts in message
            if attempt < max_attempts - 1:
                assert "attempts remaining" in response.json()["detail"]["message"]
        
        # Next attempt should lock the account
        response = await client.post("/auth/login", json={
            "email": test_member_user.email,
            "password": "WrongPassword"
        })
        assert response.status_code == 423  # Locked
        assert response.json()["detail"]["code"] == "ACCOUNT_LOCKED"
        
        # Verify user is locked in database
        await test_db.refresh(test_member_user)
        assert test_member_user.account_locked_until is not None
        # Ensure comparison is offset-aware
        locked_until = test_member_user.account_locked_until
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        assert locked_until > datetime.now(timezone.utc)


@pytest.mark.asyncio
async def test_temporary_account_locking(test_db, test_member_user, override_get_db):
    """Test that account lock expires after configured duration."""
    # Lock the account manually
    lock_duration = timedelta(seconds=2)  # Short duration for testing
    test_member_user.account_locked_until = datetime.now(timezone.utc) + lock_duration
    test_member_user.failed_login_attempts = 0
    await test_db.commit()
    
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        # Attempt login while locked
        response = await client.post("/auth/login", json={
            "email": test_member_user.email,
            "password": "MemberPass123!"
        })
        assert response.status_code == 423
        
        # Wait for lock to expire
        await asyncio.sleep(3)
        
        # Should be able to login now
        response = await client.post("/auth/login", json={
            "email": test_member_user.email,
            "password": "MemberPass123!"
        })
        assert response.status_code == 200
        assert "access_token" in response.json()


@pytest.mark.asyncio
async def test_administrator_unlock_account(test_db, test_member_user, test_admin_user, override_get_db):
    """Test that administrator can unlock a locked account."""
    # Lock the member account
    test_member_user.account_locked_until = datetime.now(timezone.utc) + timedelta(hours=1)
    test_member_user.failed_login_attempts = 5
    await test_db.commit()
    
    # Get admin token
    admin_token = create_access_token(
        data={"sub": str(test_admin_user.id), "iat": int(datetime.now(timezone.utc).timestamp())}
    )
    
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        # Admin unlocks the account
        response = await client.post(
            "/auth/admin/unlock-account",
            json={"user_id": str(test_member_user.id)},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        
        # Verify account is unlocked
        await test_db.refresh(test_member_user)
        assert test_member_user.account_locked_until is None
        assert test_member_user.failed_login_attempts == 0
        
        # Member should be able to login
        response = await client.post("/auth/login", json={
            "email": test_member_user.email,
            "password": "MemberPass123!"
        })
        assert response.status_code == 200


@pytest.mark.asyncio
async def test_jwt_revocation_by_admin(test_db, test_member_user, test_admin_user, override_get_db):
    """Test that administrator can revoke user's JWT tokens."""
    # Create valid token for member
    member_token = create_access_token(
        data={"sub": str(test_member_user.id), "iat": int(datetime.now(timezone.utc).timestamp())}
    )
    
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        # Verify token works initially
        response = await client.get(
            "/me",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        assert response.status_code == 200
        
        # Admin revokes member's tokens
        admin_token = create_access_token(
            data={"sub": str(test_admin_user.id), "iat": int(datetime.now(timezone.utc).timestamp())}
        )
        
        response = await client.post(
            "/auth/admin/revoke-sessions",
            json={"user_id": str(test_member_user.id)},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        
        # Old token should now be invalid
        response = await client.get(
            "/me",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        assert response.status_code == 401
        assert response.json()["detail"]["code"] == "TOKEN_REVOKED"


@pytest.mark.asyncio
async def test_revoke_all_my_sessions(test_db, test_member_user, override_get_db):
    """Test that user can revoke all their own sessions."""
    # Create two tokens for the same user (simulating multiple devices)
    token1 = create_access_token(
        data={"sub": str(test_member_user.id), "iat": int(datetime.now(timezone.utc).timestamp())}
    )
    
    await asyncio.sleep(1)  # Ensure different iat
    
    token2 = create_access_token(
        data={"sub": str(test_member_user.id), "iat": int(datetime.now(timezone.utc).timestamp())}
    )
    
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        # Both tokens work initially
        for token in [token1, token2]:
            response = await client.get(
                "/me",
                headers={"Authorization": f"Bearer {token}"}
            )
            assert response.status_code == 200
        
        # User revokes all their sessions using token2
        response = await client.post(
            "/auth/revoke-my-sessions",
            headers={"Authorization": f"Bearer {token2}"}
        )
        assert response.status_code == 200
        
        # Both tokens should now be invalid
        for token in [token1, token2]:
            response = await client.get(
                "/me",
                headers={"Authorization": f"Bearer {token}"}
            )
            assert response.status_code == 401


@pytest.mark.asyncio
async def test_successful_login_resets_failed_attempts(test_db, test_member_user, override_get_db):
    """Test that successful login resets failed attempt counter."""
    # Manually set some failed attempts
    test_member_user.failed_login_attempts = 3
    await test_db.commit()
    
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        # Successful login
        response = await client.post("/auth/login", json={
            "email": test_member_user.email,
            "password": "MemberPass123!"
        })
        assert response.status_code == 200
        
        # Verify counter was reset
        await test_db.refresh(test_member_user)
        assert test_member_user.failed_login_attempts == 0


# M24 Background Processing Tests

@pytest.mark.asyncio
async def test_immediate_background_task_execution():
    """Test that immediate background tasks execute."""
    from fastapi import BackgroundTasks
    
    # Track task execution
    execution_log = []
    
    async def test_task(value: str):
        execution_log.append(value)
    
    background_tasks = BackgroundTasks()
    BackgroundProcessingService.add_immediate_task(
        background_tasks,
        test_task,
        "task_executed"
    )
    
    # Execute background tasks
    await background_tasks()
    
    # Verify task ran
    assert "task_executed" in execution_log


@pytest.mark.asyncio
async def test_immediate_task_isolation():
    """Test that failure in one immediate task doesn't affect others."""
    from fastapi import BackgroundTasks
    
    execution_log = []
    
    async def failing_task():
        raise ValueError("Intentional failure")
    
    async def successful_task(value: str):
        execution_log.append(value)
    
    background_tasks = BackgroundTasks()
    
    # Add failing task first
    BackgroundProcessingService.add_immediate_task(
        background_tasks,
        failing_task
    )
    
    # Add successful task
    BackgroundProcessingService.add_immediate_task(
        background_tasks,
        successful_task,
        "success"
    )
    
    # Execute all tasks
    await background_tasks()
    
    # Successful task should have run despite failing task
    assert "success" in execution_log


# Note: Scheduled task tests require APScheduler to be installed
# They are skipped if APScheduler is not available
