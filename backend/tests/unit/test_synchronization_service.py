"""
Unit tests for synchronization service.

Tests verify payload validation, operation processing, idempotency tracking,
and lock management for offline synchronization.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
from datetime import datetime
from fastapi import HTTPException

from app.services.synchronization_service import SynchronizationService


@pytest.fixture
def mock_db():
    """Create mock database session."""
    db = AsyncMock()
    db.add = MagicMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.execute = AsyncMock()
    return db


@pytest.fixture
def sync_service(mock_db):
    """Create synchronization service instance."""
    return SynchronizationService(mock_db)


# ============================================================================
# validate_payload tests
# ============================================================================

@pytest.mark.asyncio
async def test_validate_payload_invalid_device_uuid(sync_service):
    """Test validation fails with invalid device UUID."""
    with pytest.raises(HTTPException) as exc_info:
        sync_service._validate_payload("invalid-uuid", [{"test": "data"}])
    
    assert exc_info.value.status_code == 422
    assert exc_info.value.detail["code"] == "INVALID_SYNC_PAYLOAD"
    assert "Device ID must be a valid UUID" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_validate_payload_empty_operations_list(sync_service):
    """Test validation fails with empty operations list."""
    device_id = str(uuid4())
    
    with pytest.raises(HTTPException) as exc_info:
        sync_service._validate_payload(device_id, [])
    
    assert exc_info.value.status_code == 422
    assert exc_info.value.detail["code"] == "INVALID_SYNC_PAYLOAD"
    assert "cannot be empty" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_validate_payload_non_dict_operation(sync_service):
    """Test validation fails when operation is not a dictionary."""
    device_id = str(uuid4())
    operations = ["not a dict"]
    
    with pytest.raises(HTTPException) as exc_info:
        sync_service._validate_payload(device_id, operations)
    
    assert exc_info.value.status_code == 422
    assert exc_info.value.detail["code"] == "INVALID_SYNC_PAYLOAD"
    assert "must be an object" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_validate_payload_missing_required_fields(sync_service):
    """Test validation fails when operation missing required fields."""
    device_id = str(uuid4())
    
    # Missing operationId
    operations = [{"operationType": "CHECK_IN", "createdAt": "2024-01-01", "payload": {}}]
    with pytest.raises(HTTPException) as exc_info:
        sync_service._validate_payload(device_id, operations)
    assert "missing required field: operationId" in exc_info.value.detail["message"]
    
    # Missing operationType
    operations = [{"operationId": str(uuid4()), "createdAt": "2024-01-01", "payload": {}}]
    with pytest.raises(HTTPException) as exc_info:
        sync_service._validate_payload(device_id, operations)
    assert "missing required field: operationType" in exc_info.value.detail["message"]
    
    # Missing createdAt
    operations = [{"operationId": str(uuid4()), "operationType": "CHECK_IN", "payload": {}}]
    with pytest.raises(HTTPException) as exc_info:
        sync_service._validate_payload(device_id, operations)
    assert "missing required field: createdAt" in exc_info.value.detail["message"]
    
    # Missing payload
    operations = [{"operationId": str(uuid4()), "operationType": "CHECK_IN", "createdAt": "2024-01-01"}]
    with pytest.raises(HTTPException) as exc_info:
        sync_service._validate_payload(device_id, operations)
    assert "missing required field: payload" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_validate_payload_invalid_operation_id_uuid(sync_service):
    """Test validation fails with invalid operationId UUID format."""
    device_id = str(uuid4())
    operations = [{
        "operationId": "invalid-uuid",
        "operationType": "CHECK_IN",
        "createdAt": "2024-01-01",
        "payload": {}
    }]
    
    with pytest.raises(HTTPException) as exc_info:
        sync_service._validate_payload(device_id, operations)
    
    assert exc_info.value.status_code == 422
    assert "invalid operationId format" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_validate_payload_valid(sync_service):
    """Test validation passes with valid payload."""
    device_id = str(uuid4())
    operations = [{
        "operationId": str(uuid4()),
        "operationType": "CHECK_IN",
        "createdAt": "2024-01-01T10:00:00Z",
        "payload": {"test": "data"}
    }]
    
    # Should not raise exception
    sync_service._validate_payload(device_id, operations)


# ============================================================================
# process_operation tests
# ============================================================================

@pytest.mark.asyncio
async def test_process_operation_check_in_success(sync_service):
    """Test successful CHECK_IN operation delegation."""
    member_id = str(uuid4())
    operation = {
        "operationId": str(uuid4()),
        "operationType": "CHECK_IN",
        "createdAt": "2024-01-01T10:00:00Z",
        "payload": {
            "sessionId": str(uuid4()),
            "latitude": 17.385044,
            "longitude": 78.486671,
            "gpsAccuracyMeters": 10.0,
            "photoReference": "photo123"
        }
    }
    
    with patch.object(sync_service, '_process_check_in', new_callable=AsyncMock) as mock_check_in:
        result = await sync_service._process_operation(operation, member_id)
    
    assert result["operationId"] == operation["operationId"]
    assert result["status"] == "SUCCESS"
    mock_check_in.assert_called_once_with(operation["payload"], member_id)


@pytest.mark.asyncio
async def test_process_operation_activity_progress_success(sync_service):
    """Test successful ACTIVITY_PROGRESS operation delegation."""
    member_id = str(uuid4())
    operation = {
        "operationId": str(uuid4()),
        "operationType": "ACTIVITY_PROGRESS",
        "createdAt": "2024-01-01T10:00:00Z",
        "payload": {
            "assignmentId": str(uuid4()),
            "title": "Progress Update",
            "description": "Completed task"
        }
    }
    
    with patch.object(sync_service, '_process_activity_progress', new_callable=AsyncMock) as mock_progress:
        result = await sync_service._process_operation(operation, member_id)
    
    assert result["operationId"] == operation["operationId"]
    assert result["status"] == "SUCCESS"
    mock_progress.assert_called_once_with(operation["payload"], member_id)


@pytest.mark.asyncio
async def test_process_operation_unknown_type_returns_failed(sync_service):
    """Test unknown operation type returns FAILED status."""
    member_id = str(uuid4())
    operation = {
        "operationId": str(uuid4()),
        "operationType": "UNKNOWN_TYPE",
        "createdAt": "2024-01-01T10:00:00Z",
        "payload": {}
    }
    
    result = await sync_service._process_operation(operation, member_id)
    
    assert result["operationId"] == operation["operationId"]
    assert result["status"] == "FAILED"
    assert "Unknown operation type" in result["reason"]


@pytest.mark.asyncio
async def test_process_operation_http_exception_returns_failed_with_error_code(sync_service):
    """Test HTTPException from delegated operation returns FAILED with errorCode."""
    member_id = str(uuid4())
    operation = {
        "operationId": str(uuid4()),
        "operationType": "CHECK_IN",
        "createdAt": "2024-01-01T10:00:00Z",
        "payload": {}
    }
    
    http_error = HTTPException(
        status_code=400,
        detail={
            "code": "INVALID_SESSION",
            "message": "Session not found"
        }
    )
    
    with patch.object(sync_service, '_process_check_in', new_callable=AsyncMock, side_effect=http_error):
        result = await sync_service._process_operation(operation, member_id)
    
    assert result["operationId"] == operation["operationId"]
    assert result["status"] == "FAILED"
    assert result["errorCode"] == "INVALID_SESSION"
    assert result["reason"] == "Session not found"


@pytest.mark.asyncio
async def test_process_operation_unexpected_exception_returns_generic_failed(sync_service):
    """Test unexpected exception returns generic FAILED result."""
    member_id = str(uuid4())
    operation = {
        "operationId": str(uuid4()),
        "operationType": "CHECK_IN",
        "createdAt": "2024-01-01T10:00:00Z",
        "payload": {}
    }
    
    with patch.object(sync_service, '_process_check_in', new_callable=AsyncMock, side_effect=Exception("Unexpected")):
        result = await sync_service._process_operation(operation, member_id)
    
    assert result["operationId"] == operation["operationId"]
    assert result["status"] == "FAILED"
    assert result["reason"] == "An unexpected error occurred"
    assert "errorCode" not in result


# ============================================================================
# process_check_in tests
# ============================================================================

@pytest.mark.asyncio
async def test_process_check_in_missing_session_id(sync_service):
    """Test check-in fails when sessionId is missing."""
    payload = {
        "latitude": 17.385044,
        "longitude": 78.486671,
        "gpsAccuracyMeters": 10.0,
        "photoReference": "photo123"
    }
    member_id = str(uuid4())
    
    with pytest.raises(HTTPException) as exc_info:
        await sync_service._process_check_in(payload, member_id)
    
    assert "missing required field: sessionId" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_process_check_in_missing_latitude(sync_service):
    """Test check-in fails when latitude is missing."""
    payload = {
        "sessionId": str(uuid4()),
        "longitude": 78.486671,
        "gpsAccuracyMeters": 10.0,
        "photoReference": "photo123"
    }
    member_id = str(uuid4())
    
    with pytest.raises(HTTPException) as exc_info:
        await sync_service._process_check_in(payload, member_id)
    
    assert "missing required field: latitude" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_process_check_in_missing_longitude(sync_service):
    """Test check-in fails when longitude is missing."""
    payload = {
        "sessionId": str(uuid4()),
        "latitude": 17.385044,
        "gpsAccuracyMeters": 10.0,
        "photoReference": "photo123"
    }
    member_id = str(uuid4())
    
    with pytest.raises(HTTPException) as exc_info:
        await sync_service._process_check_in(payload, member_id)
    
    assert "missing required field: longitude" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_process_check_in_missing_gps_accuracy(sync_service):
    """Test check-in fails when gpsAccuracyMeters is missing."""
    payload = {
        "sessionId": str(uuid4()),
        "latitude": 17.385044,
        "longitude": 78.486671,
        "photoReference": "photo123"
    }
    member_id = str(uuid4())
    
    with pytest.raises(HTTPException) as exc_info:
        await sync_service._process_check_in(payload, member_id)
    
    assert "missing required field: gpsAccuracyMeters" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_process_check_in_missing_photo_reference(sync_service):
    """Test check-in fails when photoReference is missing."""
    payload = {
        "sessionId": str(uuid4()),
        "latitude": 17.385044,
        "longitude": 78.486671,
        "gpsAccuracyMeters": 10.0
    }
    member_id = str(uuid4())
    
    with pytest.raises(HTTPException) as exc_info:
        await sync_service._process_check_in(payload, member_id)
    
    assert "missing required field: photoReference" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_process_check_in_invalid_session_uuid(sync_service):
    """Test check-in fails with invalid session UUID."""
    payload = {
        "sessionId": "invalid-uuid",
        "latitude": 17.385044,
        "longitude": 78.486671,
        "gpsAccuracyMeters": 10.0,
        "photoReference": "photo123"
    }
    member_id = str(uuid4())
    
    with pytest.raises(HTTPException) as exc_info:
        await sync_service._process_check_in(payload, member_id)
    
    assert "Invalid ID format" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_process_check_in_invalid_member_uuid(sync_service):
    """Test check-in fails with invalid member UUID."""
    payload = {
        "sessionId": str(uuid4()),
        "latitude": 17.385044,
        "longitude": 78.486671,
        "gpsAccuracyMeters": 10.0,
        "photoReference": "photo123"
    }
    member_id = "invalid-uuid"
    
    with pytest.raises(HTTPException) as exc_info:
        await sync_service._process_check_in(payload, member_id)
    
    assert "Invalid ID format" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_process_check_in_successful_delegation(sync_service):
    """Test check-in successfully delegates to attendance service."""
    session_id = uuid4()
    member_id = str(uuid4())
    payload = {
        "sessionId": str(session_id),
        "latitude": 17.385044,
        "longitude": 78.486671,
        "gpsAccuracyMeters": 10.0,
        "photoReference": "photo123"
    }
    
    with patch('app.services.attendance_service') as mock_attendance:
        mock_attendance.check_in = AsyncMock()
        await sync_service._process_check_in(payload, member_id)
    
    # Verify attendance service was called with correct arguments
    mock_attendance.check_in.assert_called_once()
    call_kwargs = mock_attendance.check_in.call_args.kwargs
    assert call_kwargs["session_id"] == session_id
    assert call_kwargs["lat"] == 17.385044
    assert call_kwargs["lng"] == 78.486671
    assert call_kwargs["gps_accuracy"] == 10.0
    assert call_kwargs["photo_reference"] == "photo123"
    assert call_kwargs["db"] == sync_service.db


# ============================================================================
# process_activity_progress tests
# ============================================================================

@pytest.mark.asyncio
async def test_process_activity_progress_missing_assignment_id(sync_service):
    """Test activity progress fails when assignmentId is missing."""
    payload = {
        "title": "Progress Update",
        "description": "Completed task"
    }
    member_id = str(uuid4())
    
    with pytest.raises(HTTPException) as exc_info:
        await sync_service._process_activity_progress(payload, member_id)
    
    assert "missing required field: assignmentId" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_process_activity_progress_missing_title(sync_service):
    """Test activity progress fails when title is missing."""
    payload = {
        "assignmentId": str(uuid4()),
        "description": "Completed task"
    }
    member_id = str(uuid4())
    
    with pytest.raises(HTTPException) as exc_info:
        await sync_service._process_activity_progress(payload, member_id)
    
    assert "missing required field: title" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_process_activity_progress_missing_description(sync_service):
    """Test activity progress fails when description is missing."""
    payload = {
        "assignmentId": str(uuid4()),
        "title": "Progress Update"
    }
    member_id = str(uuid4())
    
    with pytest.raises(HTTPException) as exc_info:
        await sync_service._process_activity_progress(payload, member_id)
    
    assert "missing required field: description" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_process_activity_progress_invalid_assignment_uuid(sync_service):
    """Test activity progress fails with invalid assignment UUID."""
    payload = {
        "assignmentId": "invalid-uuid",
        "title": "Progress Update",
        "description": "Completed task"
    }
    member_id = str(uuid4())
    
    with pytest.raises(HTTPException) as exc_info:
        await sync_service._process_activity_progress(payload, member_id)
    
    assert "Invalid ID format" in exc_info.value.detail["message"]


@pytest.mark.asyncio
async def test_process_activity_progress_successful_delegation(sync_service):
    """Test activity progress successfully delegates to progress service."""
    assignment_id = uuid4()
    member_id = str(uuid4())
    payload = {
        "assignmentId": str(assignment_id),
        "title": "Progress Update",
        "description": "Completed task"
    }
    
    with patch('app.services.synchronization_service.add_progress', new_callable=AsyncMock) as mock_add_progress:
        await sync_service._process_activity_progress(payload, member_id)
    
    # Verify add_progress was called with correct arguments
    mock_add_progress.assert_called_once()
    call_kwargs = mock_add_progress.call_args.kwargs
    assert call_kwargs["assignment_id"] == assignment_id
    assert call_kwargs["data"].title == "Progress Update"
    assert call_kwargs["data"].description == "Completed task"
    assert call_kwargs["db"] == sync_service.db


# ============================================================================
# is_operation_synchronized tests
# ============================================================================

@pytest.mark.asyncio
async def test_is_operation_synchronized_invalid_uuid_returns_false(sync_service, mock_db):
    """Test invalid operation UUID returns False."""
    member_id = uuid4()
    
    result = await sync_service._is_operation_synchronized("invalid-uuid", member_id)
    
    assert result is False
    mock_db.execute.assert_not_called()


@pytest.mark.asyncio
async def test_is_operation_synchronized_matching_record_returns_true(sync_service, mock_db):
    """Test matching database record returns True."""
    operation_id = str(uuid4())
    member_id = uuid4()
    
    # Mock database returning a record
    mock_result = AsyncMock()
    mock_result.scalar_one_or_none.return_value = MagicMock()  # Simulates found record
    mock_db.execute.return_value = mock_result
    
    result = await sync_service._is_operation_synchronized(operation_id, member_id)
    
    assert result is True
    mock_db.execute.assert_called_once()


@pytest.mark.asyncio
async def test_is_operation_synchronized_no_matching_record_returns_false(sync_service, mock_db):
    """Test no matching record returns False."""
    operation_id = str(uuid4())
    member_id = uuid4()
    
    # Mock database returning None
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    result = await sync_service._is_operation_synchronized(operation_id, member_id)
    
    assert result is False
    mock_db.execute.assert_called_once()


# ============================================================================
# record_synchronized_operation tests
# ============================================================================

@pytest.mark.asyncio
async def test_record_synchronized_operation_invalid_uuid_does_not_commit(sync_service, mock_db):
    """Test invalid UUID does not add or commit a record."""
    member_id = uuid4()
    
    await sync_service._record_synchronized_operation("invalid-uuid", "CHECK_IN", member_id)
    
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()


@pytest.mark.asyncio
async def test_record_synchronized_operation_valid_creates_and_commits(sync_service, mock_db):
    """Test valid UUID creates SynchronizedOperation and commits."""
    operation_id = str(uuid4())
    operation_type = "CHECK_IN"
    member_id = uuid4()
    
    await sync_service._record_synchronized_operation(operation_id, operation_type, member_id)
    
    # Verify record was added
    mock_db.add.assert_called_once()
    added_record = mock_db.add.call_args[0][0]
    assert added_record.member_id == member_id
    assert str(added_record.operation_id) == operation_id
    assert added_record.operation_type == operation_type
    
    # Verify commit was called
    mock_db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_record_synchronized_operation_commit_failure_rolls_back(sync_service, mock_db):
    """Test commit failure rolls back without propagating exception."""
    operation_id = str(uuid4())
    member_id = uuid4()
    
    # Mock commit to raise exception
    mock_db.commit.side_effect = Exception("Commit failed")
    
    # Should not raise exception
    await sync_service._record_synchronized_operation(operation_id, "CHECK_IN", member_id)
    
    # Verify rollback was called
    mock_db.rollback.assert_called_once()


# ============================================================================
# process_sync integration tests
# ============================================================================

@pytest.mark.asyncio
async def test_process_sync_validation_failure(sync_service):
    """Test process_sync fails on validation error."""
    device_id = "invalid-uuid"
    operations = []
    member_id = str(uuid4())
    
    with pytest.raises(HTTPException) as exc_info:
        await sync_service.process_sync(device_id, None, operations, member_id)
    
    assert exc_info.value.status_code == 422


@pytest.mark.asyncio
async def test_process_sync_duplicate_operation_within_session(sync_service, mock_db):
    """Test duplicate operation within same sync session returns DUPLICATE."""
    device_id = str(uuid4())
    member_id = str(uuid4())
    operation_id = str(uuid4())
    
    operations = [
        {
            "operationId": operation_id,
            "operationType": "CHECK_IN",
            "createdAt": "2024-01-01T10:00:00Z",
            "payload": {
                "sessionId": str(uuid4()),
                "latitude": 17.385044,
                "longitude": 78.486671,
                "gpsAccuracyMeters": 10.0,
                "photoReference": "photo123"
            }
        },
        {
            "operationId": operation_id,  # Same ID
            "operationType": "CHECK_IN",
            "createdAt": "2024-01-01T10:01:00Z",
            "payload": {
                "sessionId": str(uuid4()),
                "latitude": 17.385044,
                "longitude": 78.486671,
                "gpsAccuracyMeters": 10.0,
                "photoReference": "photo456"
            }
        }
    ]
    
    with patch('app.services.device_service.validate_device_access', new_callable=AsyncMock), \
         patch('app.services.sync_lock_manager.get_sync_lock_manager') as mock_lock_mgr, \
         patch.object(sync_service, '_is_operation_synchronized', new_callable=AsyncMock, return_value=False), \
         patch.object(sync_service, '_process_operation', new_callable=AsyncMock, return_value={"operationId": operation_id, "status": "SUCCESS"}), \
         patch.object(sync_service, '_record_synchronized_operation', new_callable=AsyncMock):
        
        mock_lock = AsyncMock()
        mock_lock.acquire_sync_lock.return_value = True
        mock_lock.release_sync_lock.return_value = None
        mock_lock_mgr.return_value = mock_lock
        
        result = await sync_service.process_sync(device_id, None, operations, member_id)
    
    # First operation should succeed, second should be DUPLICATE
    assert result["processed"] == 2
    assert result["successful"] == 1
    assert result["failed"] == 0
    assert result["results"][0]["status"] == "SUCCESS"
    assert result["results"][1]["status"] == "DUPLICATE"


@pytest.mark.asyncio
async def test_process_sync_already_synchronized_operation(sync_service, mock_db):
    """Test already-synchronized operation returns ALREADY_SYNCHRONIZED."""
    device_id = str(uuid4())
    member_id = str(uuid4())
    operation_id = str(uuid4())
    
    operations = [{
        "operationId": operation_id,
        "operationType": "CHECK_IN",
        "createdAt": "2024-01-01T10:00:00Z",
        "payload": {
            "sessionId": str(uuid4()),
            "latitude": 17.385044,
            "longitude": 78.486671,
            "gpsAccuracyMeters": 10.0,
            "photoReference": "photo123"
        }
    }]
    
    with patch('app.services.device_service.validate_device_access', new_callable=AsyncMock), \
         patch('app.services.sync_lock_manager.get_sync_lock_manager') as mock_lock_mgr, \
         patch.object(sync_service, '_is_operation_synchronized', new_callable=AsyncMock, return_value=True):
        
        mock_lock = AsyncMock()
        mock_lock.acquire_sync_lock.return_value = True
        mock_lock.release_sync_lock.return_value = None
        mock_lock_mgr.return_value = mock_lock
        
        result = await sync_service.process_sync(device_id, None, operations, member_id)
    
    assert result["processed"] == 1
    assert result["successful"] == 1
    assert result["failed"] == 0
    assert result["results"][0]["status"] == "ALREADY_SYNCHRONIZED"


@pytest.mark.asyncio
async def test_process_sync_lock_acquisition_failure_raises_409(sync_service):
    """Test lock acquisition failure raises HTTP 409."""
    device_id = str(uuid4())
    member_id = str(uuid4())
    operations = [{
        "operationId": str(uuid4()),
        "operationType": "CHECK_IN",
        "createdAt": "2024-01-01T10:00:00Z",
        "payload": {}
    }]
    
    with patch('app.services.device_service.validate_device_access', new_callable=AsyncMock), \
         patch('app.services.sync_lock_manager.get_sync_lock_manager') as mock_lock_mgr:
        
        mock_lock = AsyncMock()
        mock_lock.acquire_sync_lock.return_value = False  # Lock not acquired
        mock_lock_mgr.return_value = mock_lock
        
        with pytest.raises(HTTPException) as exc_info:
            await sync_service.process_sync(device_id, None, operations, member_id)
        
        assert exc_info.value.status_code == 409
        assert exc_info.value.detail["code"] == "SYNC_IN_PROGRESS"


@pytest.mark.asyncio
async def test_process_sync_lock_released_after_processing(sync_service):
    """Test lock is released after successful processing."""
    device_id = str(uuid4())
    member_id = str(uuid4())
    operations = [{
        "operationId": str(uuid4()),
        "operationType": "CHECK_IN",
        "createdAt": "2024-01-01T10:00:00Z",
        "payload": {
            "sessionId": str(uuid4()),
            "latitude": 17.385044,
            "longitude": 78.486671,
            "gpsAccuracyMeters": 10.0,
            "photoReference": "photo123"
        }
    }]
    
    with patch('app.services.device_service.validate_device_access', new_callable=AsyncMock), \
         patch('app.services.sync_lock_manager.get_sync_lock_manager') as mock_lock_mgr, \
         patch.object(sync_service, '_is_operation_synchronized', new_callable=AsyncMock, return_value=False), \
         patch.object(sync_service, '_process_operation', new_callable=AsyncMock, return_value={"operationId": operations[0]["operationId"], "status": "SUCCESS"}), \
         patch.object(sync_service, '_record_synchronized_operation', new_callable=AsyncMock):
        
        mock_lock = AsyncMock()
        mock_lock.acquire_sync_lock.return_value = True
        mock_lock.release_sync_lock = AsyncMock()
        mock_lock_mgr.return_value = mock_lock
        
        await sync_service.process_sync(device_id, None, operations, member_id)
        
        # Verify lock was released
        mock_lock.release_sync_lock.assert_called_once()


@pytest.mark.asyncio
async def test_process_sync_lock_released_on_exception(sync_service):
    """Test lock is released when processing raises exception."""
    device_id = str(uuid4())
    member_id = str(uuid4())
    operations = [{
        "operationId": str(uuid4()),
        "operationType": "CHECK_IN",
        "createdAt": "2024-01-01T10:00:00Z",
        "payload": {}
    }]
    
    with patch('app.services.device_service.validate_device_access', new_callable=AsyncMock), \
         patch('app.services.sync_lock_manager.get_sync_lock_manager') as mock_lock_mgr, \
         patch.object(sync_service, '_is_operation_synchronized', new_callable=AsyncMock, side_effect=Exception("Test error")):
        
        mock_lock = AsyncMock()
        mock_lock.acquire_sync_lock.return_value = True
        mock_lock.release_sync_lock = AsyncMock()
        mock_lock_mgr.return_value = mock_lock
        
        with pytest.raises(Exception):
            await sync_service.process_sync(device_id, None, operations, member_id)
        
        # Verify lock was released even though exception occurred
        mock_lock.release_sync_lock.assert_called_once()


@pytest.mark.asyncio
async def test_process_sync_successful_response_structure(sync_service):
    """Test successful processing returns correct response structure."""
    device_id = str(uuid4())
    member_id = str(uuid4())
    op1_id = str(uuid4())
    op2_id = str(uuid4())
    
    operations = [
        {
            "operationId": op1_id,
            "operationType": "CHECK_IN",
            "createdAt": "2024-01-01T10:00:00Z",
            "payload": {
                "sessionId": str(uuid4()),
                "latitude": 17.385044,
                "longitude": 78.486671,
                "gpsAccuracyMeters": 10.0,
                "photoReference": "photo123"
            }
        },
        {
            "operationId": op2_id,
            "operationType": "UNKNOWN",  # Will fail
            "createdAt": "2024-01-01T10:01:00Z",
            "payload": {}
        }
    ]
    
    with patch('app.services.device_service.validate_device_access', new_callable=AsyncMock), \
         patch('app.services.sync_lock_manager.get_sync_lock_manager') as mock_lock_mgr, \
         patch.object(sync_service, '_is_operation_synchronized', new_callable=AsyncMock, return_value=False), \
         patch.object(sync_service, '_record_synchronized_operation', new_callable=AsyncMock):
        
        mock_lock = AsyncMock()
        mock_lock.acquire_sync_lock.return_value = True
        mock_lock.release_sync_lock.return_value = None
        mock_lock_mgr.return_value = mock_lock
        
        result = await sync_service.process_sync(device_id, None, operations, member_id)
    
    # Verify response structure
    assert "processed" in result
    assert "successful" in result
    assert "failed" in result
    assert "lastSyncAt" in result
    assert "results" in result
    
    assert result["processed"] == 2
    assert result["successful"] == 0
    assert result["failed"] == 2
    assert isinstance(result["lastSyncAt"], str)
    assert len(result["results"]) == 2

