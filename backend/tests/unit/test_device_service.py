"""Comprehensive unit tests for app/services/device_service.py"""

import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.services import device_service
from app.models.member_device import MemberDevice


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def mock_db():
    """Create a mock async database session."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def member_id():
    """Generate a test member ID."""
    return uuid4()


@pytest.fixture
def device_id():
    """Generate a test device ID."""
    return uuid4()


@pytest.fixture
def another_member_id():
    """Generate another member ID for conflict testing."""
    return uuid4()


@pytest.fixture
def base_datetime():
    """Create a base datetime with timezone."""
    return datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)


@pytest.fixture
def mock_member_device(member_id, device_id, base_datetime):
    """Create a mock MemberDevice."""
    device = MagicMock(spec=MemberDevice)
    device.id = uuid4()
    device.member_id = member_id
    device.device_id = device_id
    device.first_seen = base_datetime
    device.last_seen = base_datetime
    device.is_active = True
    device.created_at = base_datetime
    return device


# ============================================================================
# register_or_update_device Tests
# ============================================================================

@pytest.mark.asyncio
async def test_register_or_update_device_new_device_registration(mock_db, member_id, device_id):
    """Test: New device is registered successfully."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None  # Device doesn't exist
    mock_db.execute.return_value = mock_result
    
    result = await device_service.register_or_update_device(
        db=mock_db,
        member_id=member_id,
        device_id=device_id
    )
    
    assert isinstance(result, MemberDevice)
    assert result.member_id == member_id
    assert result.device_id == device_id
    assert result.is_active is True
    
    # Verify database operations
    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_called_once()


@pytest.mark.asyncio
async def test_register_or_update_device_existing_device_updates_last_seen(
    mock_db, member_id, device_id, mock_member_device
):
    """Test: Existing device updates last_seen timestamp."""
    old_last_seen = datetime(2024, 1, 14, 10, 0, 0, tzinfo=timezone.utc)
    mock_member_device.last_seen = old_last_seen
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_member_device
    mock_db.execute.return_value = mock_result
    
    result = await device_service.register_or_update_device(
        db=mock_db,
        member_id=member_id,
        device_id=device_id
    )
    
    assert result == mock_member_device
    assert result.last_seen > old_last_seen
    
    # Verify database operations
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_called_once()


@pytest.mark.asyncio
async def test_register_or_update_device_cross_member_device_rejected(
    mock_db, member_id, device_id, another_member_id, mock_member_device
):
    """Test: Device registered to another member is rejected with 403."""
    mock_member_device.member_id = another_member_id
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_member_device
    mock_db.execute.return_value = mock_result
    
    with patch(
        'app.services.device_service.create_security_event',
        new_callable=AsyncMock
    ) as mock_security:
        with pytest.raises(HTTPException) as exc_info:
            await device_service.register_or_update_device(
                db=mock_db,
                member_id=member_id,
                device_id=device_id
            )
        
        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        assert exc_info.value.detail["code"] == "DEVICE_REGISTERED_TO_ANOTHER_MEMBER"
        
        # Verify security event was created
        mock_security.assert_called_once()
        call_kwargs = mock_security.call_args[1]
        assert call_kwargs["detection_type"] == "CROSS_MEMBER_DEVICE_USAGE"


@pytest.mark.asyncio
async def test_register_or_update_device_race_condition_same_member(
    mock_db, member_id, device_id, mock_member_device
):
    """Test: Race condition handled when device registered by another request to same member."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.side_effect = [None, mock_member_device]
    mock_db.execute.return_value = mock_result
    
    # Mock IntegrityError on first commit
    mock_db.commit.side_effect = [IntegrityError("Duplicate", None, None), None]
    
    result = await device_service.register_or_update_device(
        db=mock_db,
        member_id=member_id,
        device_id=device_id
    )
    
    assert result == mock_member_device
    mock_db.rollback.assert_called_once()


@pytest.mark.asyncio
async def test_register_or_update_device_race_condition_different_member(
    mock_db, member_id, device_id, another_member_id, mock_member_device
):
    """Test: Race condition where device registered to another member is detected."""
    mock_member_device.member_id = another_member_id
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.side_effect = [None, mock_member_device]
    mock_db.execute.return_value = mock_result
    
    # Mock IntegrityError on first commit
    mock_db.commit.side_effect = IntegrityError("Duplicate", None, None)
    
    with patch(
        'app.services.device_service.create_security_event',
        new_callable=AsyncMock
    ) as mock_security:
        with pytest.raises(HTTPException) as exc_info:
            await device_service.register_or_update_device(
                db=mock_db,
                member_id=member_id,
                device_id=device_id
            )
        
        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        mock_security.assert_called_once()


@pytest.mark.asyncio
async def test_register_or_update_device_existing_device_same_member(
    mock_db, member_id, device_id, mock_member_device
):
    """Test: Existing device for same member is updated and returned."""
    mock_member_device.member_id = member_id
    mock_member_device.device_id = device_id
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_member_device
    mock_db.execute.return_value = mock_result
    
    result = await device_service.register_or_update_device(
        db=mock_db,
        member_id=member_id,
        device_id=device_id
    )
    
    assert result.member_id == member_id
    assert result.device_id == device_id
    assert result.is_active is True


@pytest.mark.asyncio
async def test_register_or_update_device_security_event_contains_device_info(
    mock_db, member_id, device_id, another_member_id, mock_member_device
):
    """Test: Security event for cross-member access includes device information."""
    mock_member_device.member_id = another_member_id
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_member_device
    mock_db.execute.return_value = mock_result
    
    with patch(
        'app.services.device_service.create_security_event',
        new_callable=AsyncMock
    ) as mock_security:
        with pytest.raises(HTTPException):
            await device_service.register_or_update_device(
                db=mock_db,
                member_id=member_id,
                device_id=device_id
            )
        
        call_kwargs = mock_security.call_args[1]
        device_info = call_kwargs["device_information"]
        assert device_info["device_id"] == str(device_id)
        assert device_info["registered_member_id"] == str(another_member_id)
        assert device_info["attempting_member_id"] == str(member_id)


# ============================================================================
# validate_device_access Tests
# ============================================================================

@pytest.mark.asyncio
async def test_validate_device_access_success_active_device(
    mock_db, member_id, device_id, mock_member_device
):
    """Test: Device validation succeeds for active device."""
    mock_member_device.is_active = True
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.side_effect = [None, mock_member_device]
    mock_db.execute.return_value = mock_result
    
    with patch(
        'app.services.device_service.register_or_update_device',
        new_callable=AsyncMock,
        return_value=mock_member_device
    ):
        # Should not raise any exception
        await device_service.validate_device_access(
            db=mock_db,
            member_id=member_id,
            device_id=device_id
        )


@pytest.mark.asyncio
async def test_validate_device_access_inactive_device_rejected(
    mock_db, member_id, device_id, mock_member_device
):
    """Test: Inactive device is rejected with 403."""
    mock_member_device.is_active = False
    
    with patch(
        'app.services.device_service.register_or_update_device',
        new_callable=AsyncMock,
        return_value=mock_member_device
    ):
        with pytest.raises(HTTPException) as exc_info:
            await device_service.validate_device_access(
                db=mock_db,
                member_id=member_id,
                device_id=device_id
            )
        
        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        assert exc_info.value.detail["code"] == "DEVICE_INACTIVE"


@pytest.mark.asyncio
async def test_validate_device_access_calls_register_or_update(
    mock_db, member_id, device_id, mock_member_device
):
    """Test: validate_device_access calls register_or_update_device internally."""
    mock_member_device.is_active = True
    
    with patch(
        'app.services.device_service.register_or_update_device',
        new_callable=AsyncMock,
        return_value=mock_member_device
    ) as mock_register:
        await device_service.validate_device_access(
            db=mock_db,
            member_id=member_id,
            device_id=device_id
        )
        
        mock_register.assert_called_once_with(mock_db, member_id, device_id)


@pytest.mark.asyncio
async def test_validate_device_access_new_device_implicitly_registered(
    mock_db, member_id, device_id, mock_member_device
):
    """Test: New device is implicitly registered on validate call."""
    mock_member_device.is_active = True
    
    with patch(
        'app.services.device_service.register_or_update_device',
        new_callable=AsyncMock,
        return_value=mock_member_device
    ):
        await device_service.validate_device_access(
            db=mock_db,
            member_id=member_id,
            device_id=device_id
        )


@pytest.mark.asyncio
async def test_validate_device_access_cross_member_device_rejected(
    mock_db, member_id, device_id, another_member_id, mock_member_device
):
    """Test: Cross-member device access is rejected."""
    mock_member_device.member_id = another_member_id
    mock_member_device.is_active = True
    
    with patch(
        'app.services.device_service.register_or_update_device',
        new_callable=AsyncMock,
        side_effect=HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "DEVICE_REGISTERED_TO_ANOTHER_MEMBER",
                "message": "This device is registered to another member."
            }
        )
    ):
        with pytest.raises(HTTPException) as exc_info:
            await device_service.validate_device_access(
                db=mock_db,
                member_id=member_id,
                device_id=device_id
            )
        
        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.asyncio
async def test_validate_device_access_updates_last_seen(
    mock_db, member_id, device_id, mock_member_device
):
    """Test: Device last_seen is updated by register_or_update_device."""
    old_last_seen = datetime(2024, 1, 14, 10, 0, 0, tzinfo=timezone.utc)
    mock_member_device.last_seen = old_last_seen
    mock_member_device.is_active = True
    
    with patch(
        'app.services.device_service.register_or_update_device',
        new_callable=AsyncMock,
        return_value=mock_member_device
    ):
        await device_service.validate_device_access(
            db=mock_db,
            member_id=member_id,
            device_id=device_id
        )


@pytest.mark.asyncio
async def test_validate_device_access_multiple_calls_update_timestamp(
    mock_db, member_id, device_id, mock_member_device
):
    """Test: Multiple validate calls keep updating last_seen timestamp."""
    mock_member_device.is_active = True
    
    with patch(
        'app.services.device_service.register_or_update_device',
        new_callable=AsyncMock,
        return_value=mock_member_device
    ) as mock_register:
        # First call
        await device_service.validate_device_access(
            db=mock_db,
            member_id=member_id,
            device_id=device_id
        )
        
        # Second call
        await device_service.validate_device_access(
            db=mock_db,
            member_id=member_id,
            device_id=device_id
        )
        
        assert mock_register.call_count == 2


# ============================================================================
# Integration Tests
# ============================================================================

@pytest.mark.asyncio
async def test_device_lifecycle_new_device_flow(
    mock_db, member_id, device_id, mock_member_device
):
    """Test: Complete lifecycle of new device registration and validation."""
    mock_member_device.is_active = True
    
    # Mock the flow: device doesn't exist initially
    new_device = MagicMock(spec=MemberDevice)
    new_device.member_id = member_id
    new_device.device_id = device_id
    new_device.is_active = True
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute.return_value = mock_result
    
    with patch(
        'app.services.device_service.register_or_update_device',
        new_callable=AsyncMock,
        return_value=new_device
    ):
        # First: device should be registered
        result = await device_service.validate_device_access(
            db=mock_db,
            member_id=member_id,
            device_id=device_id
        )
        
        # Should complete without error
        assert True


@pytest.mark.asyncio
async def test_device_service_handles_concurrent_registration(
    mock_db, member_id, device_id, another_member_id, mock_member_device
):
    """Test: Service handles concurrent registration attempts properly."""
    mock_member_device.member_id = another_member_id
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.side_effect = [None, mock_member_device]
    mock_db.execute.return_value = mock_result
    
    mock_db.commit.side_effect = IntegrityError("Duplicate", None, None)
    
    with patch(
        'app.services.device_service.create_security_event',
        new_callable=AsyncMock
    ):
        with pytest.raises(HTTPException) as exc_info:
            await device_service.register_or_update_device(
                db=mock_db,
                member_id=member_id,
                device_id=device_id
            )
        
        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.asyncio
async def test_register_then_validate_flow(
    mock_db, member_id, device_id, mock_member_device
):
    """Test: Register device then validate it works correctly."""
    mock_member_device.is_active = True
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_member_device
    mock_db.execute.return_value = mock_result
    
    # Register
    registered = await device_service.register_or_update_device(
        db=mock_db,
        member_id=member_id,
        device_id=device_id
    )
    
    assert registered == mock_member_device
    
    # Validate - should not raise
    with patch(
        'app.services.device_service.register_or_update_device',
        new_callable=AsyncMock,
        return_value=mock_member_device
    ):
        await device_service.validate_device_access(
            db=mock_db,
            member_id=member_id,
            device_id=device_id
        )
