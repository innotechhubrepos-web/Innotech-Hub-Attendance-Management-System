"""Tests for M21 authentication audit logging integration."""

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select

from app.main import app
from app.models.activity_history import ActivityHistory, HistoryCategory
from app.core.security import hash_password, create_access_token
from app.models.user import User, UserRole
from app.core.database import get_db
from uuid import uuid4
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


@pytest.mark.asyncio
async def test_successful_login_creates_audit_record(test_db, override_get_db):
    """Test that successful login creates audit record."""
    # Create test user
    user = User(
        id=uuid4(),
        full_name="Test User",
        email="test@login.com",
        password_hash=hash_password("password123"),
        role=UserRole.MEMBER
    )
    test_db.add(user)
    await test_db.commit()
    
    # Count audit records before
    count_before = await test_db.execute(
        select(ActivityHistory).where(ActivityHistory.user_id == user.id)
    )
    before = len(count_before.scalars().all())
    
    # Login
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/auth/login",
            json={"email": "test@login.com", "password": "password123"}
        )
    
    assert response.status_code == 200
    
    # Verify audit record created
    count_after = await test_db.execute(
        select(ActivityHistory).where(ActivityHistory.user_id == user.id)
    )
    after = len(count_after.scalars().all())
    
    assert after == before + 1  # One new audit record
    
    # Verify audit record details
    audit_result = await test_db.execute(
        select(ActivityHistory)
        .where(ActivityHistory.user_id == user.id)
        .order_by(ActivityHistory.created_at.desc())
    )
    latest_audit = audit_result.scalars().first()
    
    assert latest_audit is not None
    assert latest_audit.title == "Successful Login"
    assert latest_audit.extra_data["result"] == "success"
    assert latest_audit.extra_data["email"] == "test@login.com"


@pytest.mark.asyncio
async def test_failed_login_creates_audit_record(test_db, override_get_db):
    """Test that failed login attempt creates audit record."""
    # Create test user
    user = User(
        id=uuid4(),
        full_name="Test User",
        email="test@failedlogin.com",
        password_hash=hash_password("correctpassword"),
        role=UserRole.MEMBER
    )
    test_db.add(user)
    await test_db.commit()
    
    # Count audit records before
    count_before = await test_db.execute(
        select(ActivityHistory).where(ActivityHistory.user_id == user.id)
    )
    before = len(count_before.scalars().all())
    
    # Attempt login with wrong password
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/auth/login",
            json={"email": "test@failedlogin.com", "password": "wrongpassword"}
        )
    
    assert response.status_code == 401
    
    # Verify audit record created for failed attempt
    count_after = await test_db.execute(
        select(ActivityHistory).where(ActivityHistory.user_id == user.id)
    )
    after = len(count_after.scalars().all())
    
    assert after == before + 1  # One new audit record for failed login
    
    # Verify audit record details
    audit_result = await test_db.execute(
        select(ActivityHistory)
        .where(ActivityHistory.user_id == user.id)
        .order_by(ActivityHistory.created_at.desc())
    )
    latest_audit = audit_result.scalars().first()
    
    assert latest_audit is not None
    assert latest_audit.title == "Failed Login Attempt"
    assert latest_audit.extra_data["result"] == "failed"
    assert latest_audit.extra_data["reason"] == "invalid_password"
