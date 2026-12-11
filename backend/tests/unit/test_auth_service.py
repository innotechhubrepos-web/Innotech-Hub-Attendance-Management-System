"""Unit tests for app/services/auth_service.py"""

import pytest
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import HTTPException, status

from app.models.user import User, UserRole
from app.core.security import hash_password, create_access_token
from app.core.config import settings


@pytest.fixture
def mock_db():
    """Create a mock async database session."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def test_user():
    """Create a test user object."""
    return User(
        id=uuid4(),
        full_name="Test User",
        email="test@example.com",
        password_hash=hash_password("TestPassword123!"),
        role=UserRole.MEMBER,
        failed_login_attempts=0,
        account_locked_until=None,
        jwt_revoked_at=None,
        created_at=datetime.now(timezone.utc)
    )


@pytest.fixture
def admin_user():
    """Create a test admin user object."""
    return User(
        id=uuid4(),
        full_name="Test Admin",
        email="admin@example.com",
        password_hash=hash_password("AdminPassword123!"),
        role=UserRole.ADMIN,
        failed_login_attempts=0,
        account_locked_until=None,
        jwt_revoked_at=None,
        created_at=datetime.now(timezone.utc)
    )


# ============================================================================
# Tests for _check_account_lock
# ============================================================================

@pytest.mark.asyncio
async def test_check_account_lock_account_not_locked(test_user):
    """Test _check_account_lock with unlocked account."""
    from app.services.auth_service import _check_account_lock
    
    test_user.account_locked_until = None
    
    # Should not raise
    await _check_account_lock(test_user)


@pytest.mark.asyncio
async def test_check_account_lock_lock_expired(test_user):
    """Test _check_account_lock with expired lock."""
    from app.services.auth_service import _check_account_lock
    
    # Set lock to 1 minute ago
    test_user.account_locked_until = datetime.now(timezone.utc) - timedelta(minutes=1)
    
    # Should not raise
    await _check_account_lock(test_user)


@pytest.mark.asyncio
async def test_check_account_lock_account_locked(test_user):
    """Test _check_account_lock with active lock."""
    from app.services.auth_service import _check_account_lock
    
    # Set lock to 30 minutes in the future
    test_user.account_locked_until = datetime.now(timezone.utc) + timedelta(minutes=30)
    
    with pytest.raises(HTTPException) as exc_info:
        await _check_account_lock(test_user)
    
    assert exc_info.value.status_code == status.HTTP_423_LOCKED
    assert exc_info.value.detail["code"] == "ACCOUNT_LOCKED"
    assert "locked_until" in exc_info.value.detail
    assert "Try again in" in exc_info.value.detail["message"]


# ============================================================================
# Tests for _handle_failed_login
# ============================================================================

@pytest.mark.asyncio
async def test_handle_failed_login_increments_attempts(test_user, mock_db):
    """Test _handle_failed_login increments failed attempts counter."""
    from app.services.auth_service import _handle_failed_login
    
    test_user.failed_login_attempts = 0
    mock_db.commit = AsyncMock()
    
    # Mock the audit log service
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        with pytest.raises(HTTPException) as exc_info:
            await _handle_failed_login(mock_db, test_user, "test@example.com")
    
    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc_info.value.detail["code"] == "INVALID_CREDENTIALS"
    assert test_user.failed_login_attempts == 1


@pytest.mark.asyncio
async def test_handle_failed_login_not_at_max_attempts(test_user, mock_db):
    """Test _handle_failed_login error message when not at max attempts."""
    from app.services.auth_service import _handle_failed_login
    
    test_user.failed_login_attempts = 2
    mock_db.commit = AsyncMock()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        with pytest.raises(HTTPException) as exc_info:
            await _handle_failed_login(mock_db, test_user, "test@example.com")
    
    # After increment: 2+1=3, remaining = 5-3 = 2
    assert "2 attempts remaining" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_handle_failed_login_locks_account_at_max_attempts(test_user, mock_db):
    """Test _handle_failed_login locks account when max attempts reached."""
    from app.services.auth_service import _handle_failed_login
    
    # Set to one before max
    test_user.failed_login_attempts = settings.MAX_FAILED_LOGIN_ATTEMPTS - 1
    mock_db.commit = AsyncMock()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        with pytest.raises(HTTPException) as exc_info:
            await _handle_failed_login(mock_db, test_user, "test@example.com")
    
    # Should be locked now
    assert test_user.account_locked_until is not None
    # Counter should be reset
    assert test_user.failed_login_attempts == 0
    # Message should mention account locked
    assert "5 attempts remaining" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_handle_failed_login_audit_logging_failure_not_propagated(test_user, mock_db):
    """Test _handle_failed_login doesn't propagate audit logging failures."""
    from app.services.auth_service import _handle_failed_login
    
    test_user.failed_login_attempts = 0
    mock_db.commit = AsyncMock()
    
    # Mock audit logging to raise
    with patch('app.services.audit_log_service.record_event', side_effect=Exception("DB error")):
        # Should not raise from the audit logging error
        with pytest.raises(HTTPException) as exc_info:
            await _handle_failed_login(mock_db, test_user, "test@example.com")
        
        # Should still be the auth error
        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Tests for _handle_successful_login
# ============================================================================

@pytest.mark.asyncio
async def test_handle_successful_login_resets_failed_attempts(test_user, mock_db):
    """Test _handle_successful_login resets failed attempts."""
    from app.services.auth_service import _handle_successful_login
    
    test_user.failed_login_attempts = 3
    mock_db.commit = AsyncMock()
    
    await _handle_successful_login(mock_db, test_user)
    
    assert test_user.failed_login_attempts == 0
    mock_db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_handle_successful_login_already_zero_attempts(test_user, mock_db):
    """Test _handle_successful_login when attempts already zero."""
    from app.services.auth_service import _handle_successful_login
    
    test_user.failed_login_attempts = 0
    mock_db.commit = AsyncMock()
    
    await _handle_successful_login(mock_db, test_user)
    
    # commit should not be called if already 0
    mock_db.commit.assert_not_called()


# ============================================================================
# Tests for authenticate_user
# ============================================================================

@pytest.mark.asyncio
async def test_authenticate_user_user_not_found(mock_db):
    """Test authenticate_user with non-existent user."""
    from app.services.auth_service import authenticate_user
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=None)
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    with pytest.raises(HTTPException) as exc_info:
        await authenticate_user("nonexistent@example.com", "password", mock_db)
    
    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc_info.value.detail["code"] == "INVALID_CREDENTIALS"


@pytest.mark.asyncio
async def test_authenticate_user_account_locked(test_user, mock_db):
    """Test authenticate_user with locked account."""
    from app.services.auth_service import authenticate_user
    
    test_user.account_locked_until = datetime.now(timezone.utc) + timedelta(minutes=30)
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    with pytest.raises(HTTPException) as exc_info:
        await authenticate_user("test@example.com", "TestPassword123!", mock_db)
    
    assert exc_info.value.status_code == status.HTTP_423_LOCKED
    assert exc_info.value.detail["code"] == "ACCOUNT_LOCKED"


@pytest.mark.asyncio
async def test_authenticate_user_wrong_password(test_user, mock_db):
    """Test authenticate_user with wrong password."""
    from app.services.auth_service import authenticate_user
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        with pytest.raises(HTTPException) as exc_info:
            await authenticate_user("test@example.com", "WrongPassword", mock_db)
    
    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert test_user.failed_login_attempts == 1


@pytest.mark.asyncio
async def test_authenticate_user_success(test_user, mock_db):
    """Test authenticate_user with correct credentials."""
    from app.services.auth_service import authenticate_user
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    
    user = await authenticate_user("test@example.com", "TestPassword123!", mock_db)
    
    assert user.id == test_user.id
    assert user.email == test_user.email


@pytest.mark.asyncio
async def test_authenticate_user_resets_failed_attempts_on_success(test_user, mock_db):
    """Test authenticate_user resets failed attempts on successful login."""
    from app.services.auth_service import authenticate_user
    
    test_user.failed_login_attempts = 2
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    
    await authenticate_user("test@example.com", "TestPassword123!", mock_db)
    
    assert test_user.failed_login_attempts == 0


# ============================================================================
# Tests for login
# ============================================================================

@pytest.mark.asyncio
async def test_login_user_not_found(mock_db):
    """Test login with non-existent user."""
    from app.services.auth_service import login
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=None)
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        with pytest.raises(HTTPException) as exc_info:
            await login("nonexistent@example.com", "password", mock_db)
    
    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc_info.value.detail["code"] == "INVALID_CREDENTIALS"


@pytest.mark.asyncio
async def test_login_account_locked(test_user, mock_db):
    """Test login with locked account."""
    from app.services.auth_service import login
    
    test_user.account_locked_until = datetime.now(timezone.utc) + timedelta(minutes=30)
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    with pytest.raises(HTTPException) as exc_info:
        await login("test@example.com", "TestPassword123!", mock_db)
    
    assert exc_info.value.status_code == status.HTTP_423_LOCKED


@pytest.mark.asyncio
async def test_login_wrong_password(test_user, mock_db):
    """Test login with wrong password."""
    from app.services.auth_service import login
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        with pytest.raises(HTTPException) as exc_info:
            await login("test@example.com", "WrongPassword", mock_db)
    
    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.asyncio
async def test_login_success_returns_token(test_user, mock_db):
    """Test login success returns JWT token."""
    from app.services.auth_service import login
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        response = await login("test@example.com", "TestPassword123!", mock_db)
    
    assert "access_token" in response
    assert response["token_type"] == "bearer"
    assert response["expires_in_minutes"] == settings.JWT_EXPIRATION_MINUTES
    assert "user" in response


@pytest.mark.asyncio
async def test_login_success_user_data(test_user, mock_db):
    """Test login success includes correct user data."""
    from app.services.auth_service import login
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        response = await login("test@example.com", "TestPassword123!", mock_db)
    
    user_data = response["user"]
    assert user_data["id"] == test_user.id
    assert user_data["email"] == test_user.email
    assert user_data["full_name"] == test_user.full_name
    assert user_data["role"] == test_user.role.value


@pytest.mark.asyncio
async def test_login_success_token_contains_iat(test_user, mock_db):
    """Test login success token contains issued-at timestamp."""
    from app.services.auth_service import login
    from app.core.security import decode_access_token
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        response = await login("test@example.com", "TestPassword123!", mock_db)
    
    token = response["access_token"]
    payload = decode_access_token(token)
    
    assert "iat" in payload
    assert isinstance(payload["iat"], int)


@pytest.mark.asyncio
async def test_login_success_resets_failed_attempts(test_user, mock_db):
    """Test login success resets failed attempts."""
    from app.services.auth_service import login
    
    test_user.failed_login_attempts = 2
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        await login("test@example.com", "TestPassword123!", mock_db)
    
    assert test_user.failed_login_attempts == 0


# ============================================================================
# Tests for unlock_account
# ============================================================================

@pytest.mark.asyncio
async def test_unlock_account_user_not_found(mock_db):
    """Test unlock_account with non-existent user."""
    from app.services.auth_service import unlock_account
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=None)
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    admin_id = uuid4()
    user_id = uuid4()
    
    with pytest.raises(HTTPException) as exc_info:
        await unlock_account(user_id, admin_id, mock_db)
    
    assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
    assert exc_info.value.detail["code"] == "USER_NOT_FOUND"


@pytest.mark.asyncio
async def test_unlock_account_success(test_user, mock_db):
    """Test unlock_account successfully unlocks account."""
    from app.services.auth_service import unlock_account
    
    test_user.account_locked_until = datetime.now(timezone.utc) + timedelta(minutes=30)
    test_user.failed_login_attempts = 3
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    admin_id = uuid4()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        user = await unlock_account(test_user.id, admin_id, mock_db)
    
    assert user.account_locked_until is None
    assert user.failed_login_attempts == 0
    mock_db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_unlock_account_already_unlocked(test_user, mock_db):
    """Test unlock_account on already unlocked account."""
    from app.services.auth_service import unlock_account
    
    test_user.account_locked_until = None
    test_user.failed_login_attempts = 0
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    admin_id = uuid4()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        await unlock_account(test_user.id, admin_id, mock_db)
    
    assert test_user.account_locked_until is None
    assert test_user.failed_login_attempts == 0


@pytest.mark.asyncio
async def test_unlock_account_audit_logged(test_user, mock_db):
    """Test unlock_account creates audit log."""
    from app.services.auth_service import unlock_account
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    admin_id = uuid4()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock) as mock_audit:
        await unlock_account(test_user.id, admin_id, mock_db)
    
    mock_audit.assert_called_once()
    call_kwargs = mock_audit.call_args[1]
    assert call_kwargs["title"] == "Account Unlocked"


# ============================================================================
# Tests for revoke_user_jwt
# ============================================================================

@pytest.mark.asyncio
async def test_revoke_user_jwt_user_not_found(mock_db):
    """Test revoke_user_jwt with non-existent user."""
    from app.services.auth_service import revoke_user_jwt
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=None)
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    admin_id = uuid4()
    user_id = uuid4()
    
    with pytest.raises(HTTPException) as exc_info:
        await revoke_user_jwt(user_id, admin_id, mock_db)
    
    assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
    assert exc_info.value.detail["code"] == "USER_NOT_FOUND"


@pytest.mark.asyncio
async def test_revoke_user_jwt_by_admin(test_user, mock_db):
    """Test revoke_user_jwt by administrator."""
    from app.services.auth_service import revoke_user_jwt
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    admin_id = uuid4()
    
    before_revoke = test_user.jwt_revoked_at
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        user = await revoke_user_jwt(test_user.id, admin_id, mock_db)
    
    assert user.jwt_revoked_at is not None
    assert user.jwt_revoked_at != before_revoke
    mock_db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_revoke_user_jwt_self_initiated(test_user, mock_db):
    """Test revoke_user_jwt self-initiated (user revoking own tokens)."""
    from app.services.auth_service import revoke_user_jwt
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock) as mock_audit:
        await revoke_user_jwt(test_user.id, test_user.id, mock_db)
    
    # Should be logged with initiator as "user"
    call_kwargs = mock_audit.call_args[1]
    extra_data = call_kwargs["extra_data"]
    assert extra_data["initiator"] == "user"


@pytest.mark.asyncio
async def test_revoke_user_jwt_admin_initiated(test_user, mock_db):
    """Test revoke_user_jwt admin-initiated."""
    from app.services.auth_service import revoke_user_jwt
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    admin_id = uuid4()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock) as mock_audit:
        await revoke_user_jwt(test_user.id, admin_id, mock_db)
    
    # Should be logged with initiator as "administrator"
    call_kwargs = mock_audit.call_args[1]
    extra_data = call_kwargs["extra_data"]
    assert extra_data["initiator"] == "administrator"


@pytest.mark.asyncio
async def test_revoke_user_jwt_none_admin_id(test_user, mock_db):
    """Test revoke_user_jwt with None admin_id."""
    from app.services.auth_service import revoke_user_jwt
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        await revoke_user_jwt(test_user.id, None, mock_db)
    
    assert test_user.jwt_revoked_at is not None


@pytest.mark.asyncio
async def test_revoke_user_jwt_sets_timestamp(test_user, mock_db):
    """Test revoke_user_jwt sets correct timestamp."""
    from app.services.auth_service import revoke_user_jwt
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    before = datetime.now(timezone.utc)
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock):
        user = await revoke_user_jwt(test_user.id, uuid4(), mock_db)
    
    after = datetime.now(timezone.utc)
    
    assert user.jwt_revoked_at is not None
    assert before <= user.jwt_revoked_at <= after


@pytest.mark.asyncio
async def test_revoke_user_jwt_audit_logged(test_user, mock_db):
    """Test revoke_user_jwt creates audit log."""
    from app.services.auth_service import revoke_user_jwt
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = MagicMock(return_value=test_user)
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    admin_id = uuid4()
    
    with patch('app.services.audit_log_service.record_event', new_callable=AsyncMock) as mock_audit:
        await revoke_user_jwt(test_user.id, admin_id, mock_db)
    
    mock_audit.assert_called_once()
    call_kwargs = mock_audit.call_args[1]
    assert call_kwargs["title"] == "JWT Tokens Revoked"
    assert "revoked_at" in call_kwargs["extra_data"]

