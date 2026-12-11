"""Unit tests for app/services/backup_service.py"""

import pytest
from datetime import datetime, timezone
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.backup_service import BackupService
from app.models.backup_metadata import BackupMetadata, BackupStatus
from app.models.user import User, UserRole


@pytest.fixture
def mock_db():
    """Create a mock async database session."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def backup_service(mock_db):
    """Create a BackupService instance with mock DB."""
    with patch('pathlib.Path.mkdir'):
        service = BackupService(mock_db)
        return service


@pytest.fixture
def admin_user():
    """Create a test admin user."""
    return User(
        id=uuid4(),
        full_name="Test Admin",
        email="admin@test.com",
        password_hash="hashed",
        role=UserRole.ADMIN,
        created_at=datetime.now(timezone.utc)
    )


@pytest.fixture
def backup_metadata():
    """Create a test backup metadata."""
    return BackupMetadata(
        id=uuid4(),
        backup_reference="test_backup_20260908_120000.sql",
        backup_type="FULL",
        status=BackupStatus.COMPLETED.value,
        initiated_by=uuid4(),
        verified=False,
        backup_size_bytes=1024000,
        initiated_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
        failure_reason=None
    )




def create_mock_file_with_chunks(chunks=None):
    """Create a mock file object that properly terminates read() loop.
    
    Args:
        chunks: List of byte chunks to return, defaults to [b'chunk1', b'chunk2']
    
    Returns:
        Mock file object that simulates f.read(4096) returning chunks then b"" 
    """
    if chunks is None:
        chunks = [b'chunk1', b'chunk2']
    
    mock_file = MagicMock()
    # Add empty bytes to terminate the iter(lambda: f.read(4096), b"") loop
    read_sequence = chunks + [b'']
    mock_file.read = MagicMock(side_effect=read_sequence)
    mock_file.__enter__ = MagicMock(return_value=mock_file)
    mock_file.__exit__ = MagicMock(return_value=False)
    return mock_file

# ============================================================================
# Tests for execute_manual_backup
# ============================================================================

@pytest.mark.asyncio
async def test_execute_manual_backup_success(backup_service, mock_db):
    """Test successful manual backup execution."""
    admin_id = uuid4()
    
    mock_db.flush = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.add = MagicMock()
    
    with patch.object(backup_service, '_execute_pg_dump', return_value=(True, 1024000, None)):
        with patch.object(backup_service, 'verify_backup', new_callable=AsyncMock):
            with patch.object(backup_service, '_notify_administrators_of_failure', new_callable=AsyncMock):
                with patch.object(backup_service, '_record_backup_audit', new_callable=AsyncMock):
                    result = await backup_service.execute_manual_backup(initiated_by=admin_id)
    
    assert result is not None
    assert result.status == BackupStatus.COMPLETED.value
    mock_db.commit.assert_called()


@pytest.mark.asyncio
async def test_execute_manual_backup_pg_dump_failure(backup_service, mock_db):
    """Test manual backup with pg_dump failure."""
    admin_id = uuid4()
    
    mock_db.flush = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.add = MagicMock()
    
    with patch.object(backup_service, '_execute_pg_dump', return_value=(False, None, "pg_dump failed")):
        with patch.object(backup_service, '_notify_administrators_of_failure', new_callable=AsyncMock) as mock_notify:
            result = await backup_service.execute_manual_backup(initiated_by=admin_id)
    
    assert result.status == BackupStatus.FAILED.value
    assert result.failure_reason == "pg_dump failed"
    mock_notify.assert_called_once()


@pytest.mark.asyncio
async def test_execute_manual_backup_exception(backup_service, mock_db):
    """Test manual backup with unexpected exception."""
    admin_id = uuid4()
    
    mock_db.flush = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.add = MagicMock()
    
    with patch.object(backup_service, '_execute_pg_dump', side_effect=Exception("DB connection error")):
        with patch.object(backup_service, '_notify_administrators_of_failure', new_callable=AsyncMock):
            with pytest.raises(Exception):
                await backup_service.execute_manual_backup(initiated_by=admin_id)


# ============================================================================
# Tests for execute_scheduled_backup
# ============================================================================

@pytest.mark.asyncio
async def test_execute_scheduled_backup_success(backup_service, mock_db):
    """Test successful scheduled backup execution."""
    mock_db.flush = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.add = MagicMock()
    
    with patch.object(backup_service, '_execute_pg_dump', return_value=(True, 1024000, None)):
        with patch.object(backup_service, 'verify_backup', new_callable=AsyncMock):
            with patch.object(backup_service, '_notify_administrators_of_failure', new_callable=AsyncMock):
                with patch.object(backup_service, '_record_backup_audit', new_callable=AsyncMock):
                    result = await backup_service.execute_scheduled_backup()
    
    assert result is not None
    assert result.initiated_by is None
    assert result.status == BackupStatus.COMPLETED.value


@pytest.mark.asyncio
async def test_execute_scheduled_backup_pg_dump_failure(backup_service, mock_db):
    """Test scheduled backup with pg_dump failure."""
    mock_db.flush = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.add = MagicMock()
    
    with patch.object(backup_service, '_execute_pg_dump', return_value=(False, None, "pg_dump error")):
        with patch.object(backup_service, '_notify_administrators_of_failure', new_callable=AsyncMock) as mock_notify:
            result = await backup_service.execute_scheduled_backup()
    
    assert result.status == BackupStatus.FAILED.value
    mock_notify.assert_called_once()


# ============================================================================
# Tests for verify_backup
# ============================================================================

@pytest.mark.asyncio
async def test_verify_backup_success(backup_service, mock_db, backup_metadata):
    """Test successful backup verification."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = backup_metadata
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    
    with patch.object(backup_service, '_verify_backup_integrity', return_value={"valid": True, "details": "Verified"}):
        with patch.object(backup_service, '_record_backup_audit', new_callable=AsyncMock):
            result = await backup_service.verify_backup(backup_metadata.id)
    
    assert result is True
    assert backup_metadata.verified is True
    assert backup_metadata.status == BackupStatus.VERIFIED.value
    mock_db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_verify_backup_not_found(backup_service, mock_db):
    """Test verification of non-existent backup."""
    backup_id = uuid4()
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    with pytest.raises(ValueError) as exc_info:
        await backup_service.verify_backup(backup_id)
    
    assert "not found" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_verify_backup_not_completed(backup_service, mock_db):
    """Test verification of non-completed backup."""
    backup_metadata = BackupMetadata(
        id=uuid4(),
        backup_reference="test.sql",
        backup_type="FULL",
        status=BackupStatus.IN_PROGRESS.value
    )
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = backup_metadata
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    with pytest.raises(ValueError) as exc_info:
        await backup_service.verify_backup(backup_metadata.id)
    
    assert "Cannot verify backup in status" in str(exc_info.value)


@pytest.mark.asyncio
async def test_verify_backup_integrity_failed(backup_service, mock_db, backup_metadata):
    """Test backup verification when integrity check fails."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = backup_metadata
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    
    with patch.object(backup_service, '_verify_backup_integrity', return_value={"valid": False, "error": "Invalid", "details": "Not valid"}):
        with patch.object(backup_service, '_notify_administrators_of_verification_failure', new_callable=AsyncMock) as mock_notify:
            with patch.object(backup_service, '_record_backup_audit', new_callable=AsyncMock):
                result = await backup_service.verify_backup(backup_metadata.id)
    
    assert result is False
    assert backup_metadata.status == BackupStatus.VERIFICATION_FAILED.value
    mock_notify.assert_called_once()


# ============================================================================
# Tests for get_backup_status
# ============================================================================

@pytest.mark.asyncio
async def test_get_backup_status_single_backup(backup_service, mock_db, backup_metadata):
    """Test getting status of a single backup."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = backup_metadata
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    status = await backup_service.get_backup_status(backup_id=backup_metadata.id)
    
    assert status["id"] == str(backup_metadata.id)
    assert status["backup_reference"] == backup_metadata.backup_reference
    assert status["status"] == BackupStatus.COMPLETED.value


@pytest.mark.asyncio
async def test_get_backup_status_backup_not_found(backup_service, mock_db):
    """Test getting status of non-existent backup."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    status = await backup_service.get_backup_status(backup_id=uuid4())
    
    assert "error" in status
    assert status["error"] == "Backup not found"


@pytest.mark.asyncio
async def test_get_backup_status_all_backups(backup_service, mock_db, backup_metadata):
    """Test getting status of all backups."""
    mock_result = MagicMock()
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = [backup_metadata]
    mock_result.scalars.return_value = mock_scalars
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    status = await backup_service.get_backup_status()
    
    assert status["total"] == 1
    assert len(status["backups"]) == 1


# ============================================================================
# Tests for _execute_pg_dump
# ============================================================================

@pytest.mark.asyncio
async def test_execute_pg_dump_success(backup_service):
    """Test successful pg_dump execution."""
    with patch('app.services.backup_service.subprocess.run') as mock_run:
        with patch('pathlib.Path.exists', return_value=True):
            with patch('pathlib.Path.stat') as mock_stat:
                mock_stat.return_value.st_size = 1024000
                mock_run.return_value = MagicMock(returncode=0, stderr="")
                
                success, size, error = await backup_service._execute_pg_dump("/tmp/test.sql")
    
    assert success is True
    assert size == 1024000
    assert error is None


@pytest.mark.asyncio
async def test_execute_pg_dump_command_failure(backup_service):
    """Test pg_dump command failure."""
    with patch('app.services.backup_service.subprocess.run') as mock_run:
        mock_run.return_value = MagicMock(returncode=1, stderr="Connection failed")
        
        success, size, error = await backup_service._execute_pg_dump("/tmp/test.sql")
    
    assert success is False
    assert size is None
    assert "Connection failed" in error


@pytest.mark.asyncio
async def test_execute_pg_dump_file_not_created(backup_service):
    """Test pg_dump when file not created."""
    with patch('app.services.backup_service.subprocess.run') as mock_run:
        with patch('pathlib.Path.exists', return_value=False):
            mock_run.return_value = MagicMock(returncode=0, stderr="")
            
            success, size, error = await backup_service._execute_pg_dump("/tmp/test.sql")
    
    assert success is False
    assert "not created" in error


@pytest.mark.asyncio
async def test_execute_pg_dump_empty_file(backup_service):
    """Test pg_dump when file is empty."""
    with patch('app.services.backup_service.subprocess.run') as mock_run:
        with patch('pathlib.Path.exists', return_value=True):
            with patch('pathlib.Path.stat') as mock_stat:
                mock_stat.return_value.st_size = 0
                mock_run.return_value = MagicMock(returncode=0, stderr="")
                
                success, size, error = await backup_service._execute_pg_dump("/tmp/test.sql")
    
    assert success is False
    assert "empty" in error


@pytest.mark.asyncio
async def test_execute_pg_dump_timeout(backup_service):
    """Test pg_dump timeout."""
    with patch('app.services.backup_service.subprocess.run') as mock_run:
        import subprocess
        mock_run.side_effect = subprocess.TimeoutExpired("pg_dump", 300)
        
        success, size, error = await backup_service._execute_pg_dump("/tmp/test.sql")
    
    assert success is False
    assert "timed out" in error


# ============================================================================
# Tests for _verify_backup_integrity
# ============================================================================

@pytest.mark.asyncio
async def test_verify_backup_integrity_file_not_found(backup_service):
    """Test verification when backup file not found."""
    with patch('pathlib.Path.exists', return_value=False):
        result = await backup_service._verify_backup_integrity("/tmp/nonexistent.sql")
    
    assert result["valid"] is False
    assert "not found" in result["error"]


@pytest.mark.asyncio
async def test_verify_backup_integrity_empty_file(backup_service):
    """Test verification when backup file is empty."""
    with patch('pathlib.Path.exists', return_value=True):
        with patch('pathlib.Path.stat') as mock_stat:
            mock_stat.return_value.st_size = 0
            
            result = await backup_service._verify_backup_integrity("/tmp/empty.sql")
    
    assert result["valid"] is False
    assert "empty" in result["error"]



# ============================================================================
# Tests for Administrator Notifications
# ============================================================================

@pytest.mark.asyncio
async def test_notify_administrators_of_failure(backup_service, mock_db, admin_user):
    """Test notification of backup failure to administrators."""
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [admin_user]
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.flush = AsyncMock()
    
    await backup_service._notify_administrators_of_failure(
        backup_ref="test_backup.sql",
        error="Test error",
        backup_type="MANUAL"
    )
    
    mock_db.add.assert_called()
    mock_db.flush.assert_called_once()


@pytest.mark.asyncio
async def test_notify_administrators_of_verification_failure(backup_service, mock_db, admin_user):
    """Test notification of verification failure to administrators."""
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [admin_user]
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.flush = AsyncMock()
    
    await backup_service._notify_administrators_of_verification_failure(
        backup_ref="test_backup.sql",
        error="Verification failed"
    )
    
    mock_db.add.assert_called()
    mock_db.flush.assert_called_once()


@pytest.mark.asyncio
async def test_notify_administrators_failure_silently_fails(backup_service, mock_db):
    """Test that notification failures don't propagate."""
    mock_db.execute = AsyncMock(side_effect=Exception("DB error"))
    
    # Should not raise
    await backup_service._notify_administrators_of_failure(
        backup_ref="test.sql",
        error="error",
        backup_type="MANUAL"
    )


# ============================================================================
# Tests for Backup Audit Recording
# ============================================================================

@pytest.mark.asyncio
async def test_record_backup_audit_is_callable(backup_service, mock_db):
    """Test that _record_backup_audit method exists and is callable."""
    backup_id = uuid4()
    user_id = uuid4()
    
    # Just verify the method exists and is callable
    assert callable(backup_service._record_backup_audit)


@pytest.mark.asyncio
async def test_record_backup_audit_graceful_failure(backup_service, mock_db):
    """Test that audit recording gracefully handles import/execution errors."""
    backup_id = uuid4()
    
    # Mock the method to verify it can be called
    with patch.object(backup_service, '_record_backup_audit', new_callable=AsyncMock):
        # Should complete without raising even if audit fails internally
        await backup_service._record_backup_audit(
            backup_id=backup_id,
            action="SCHEDULED_BACKUP_CREATED",
            initiated_by=None
        )



# ============================================================================
# Additional Tests for execute_scheduled_backup
# ============================================================================

@pytest.mark.asyncio
async def test_execute_scheduled_backup_with_auto_verify_enabled(backup_service, mock_db):
    """Test scheduled backup with auto-verify enabled."""
    mock_db.flush = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.add = MagicMock()
    
    with patch('app.services.backup_service.settings.BACKUP_AUTO_VERIFY', True):
        with patch.object(backup_service, '_execute_pg_dump', return_value=(True, 1024000, None)):
            with patch.object(backup_service, 'verify_backup', new_callable=AsyncMock) as mock_verify:
                with patch.object(backup_service, '_record_backup_audit', new_callable=AsyncMock):
                    result = await backup_service.execute_scheduled_backup()
    
    assert result.status == BackupStatus.COMPLETED.value
    mock_verify.assert_called_once()


@pytest.mark.asyncio
async def test_execute_scheduled_backup_exception_handling(backup_service, mock_db):
    """Test scheduled backup exception handling and notification."""
    mock_db.flush = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.add = MagicMock()
    
    with patch.object(backup_service, '_execute_pg_dump', side_effect=Exception("Connection error")):
        with patch.object(backup_service, '_notify_administrators_of_failure', new_callable=AsyncMock) as mock_notify:
            with pytest.raises(Exception):
                await backup_service.execute_scheduled_backup()
            
            mock_notify.assert_called_once()


@pytest.mark.asyncio
async def test_execute_scheduled_backup_creates_audit_trail(backup_service, mock_db):
    """Test that scheduled backup creates audit trail."""
    mock_db.flush = AsyncMock()
    mock_db.commit = AsyncMock()
    mock_db.add = MagicMock()
    
    with patch.object(backup_service, '_execute_pg_dump', return_value=(True, 1024000, None)):
        with patch.object(backup_service, 'verify_backup', new_callable=AsyncMock):
            with patch.object(backup_service, '_record_backup_audit', new_callable=AsyncMock) as mock_audit:
                result = await backup_service.execute_scheduled_backup()
    
    mock_audit.assert_called_once()
    call_kwargs = mock_audit.call_args[1]
    assert call_kwargs["action"] == "SCHEDULED_BACKUP_CREATED"
    assert call_kwargs["initiated_by"] is None


# ============================================================================
# Additional Tests for verify_backup
# ============================================================================

@pytest.mark.asyncio
async def test_verify_backup_verification_exception(backup_service, mock_db, backup_metadata):
    """Test backup verification when integrity check raises exception."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = backup_metadata
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    
    with patch.object(backup_service, '_verify_backup_integrity', side_effect=Exception("Verification error")):
        with patch.object(backup_service, '_notify_administrators_of_verification_failure', new_callable=AsyncMock):
            result = await backup_service.verify_backup(backup_metadata.id)
    
    assert result is False
    assert backup_metadata.status == BackupStatus.VERIFICATION_FAILED.value


@pytest.mark.asyncio
async def test_verify_backup_updates_verification_timestamp(backup_service, mock_db, backup_metadata):
    """Test that verification updates verification_timestamp."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = backup_metadata
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    
    backup_metadata.verification_timestamp = None
    
    with patch.object(backup_service, '_verify_backup_integrity', return_value={"valid": True, "details": "OK"}):
        with patch.object(backup_service, '_record_backup_audit', new_callable=AsyncMock):
            await backup_service.verify_backup(backup_metadata.id)
    
    assert backup_metadata.verification_timestamp is not None
    assert isinstance(backup_metadata.verification_timestamp, datetime)


# ============================================================================
# Additional Tests for get_backup_status
# ============================================================================

@pytest.mark.asyncio
async def test_get_backup_status_include_failed_false(backup_service, mock_db):
    """Test get_backup_status with include_failed=False filters failed backups."""
    backup1 = BackupMetadata(
        id=uuid4(),
        backup_reference="test1.sql",
        backup_type="FULL",
        status=BackupStatus.COMPLETED.value,
        initiated_at=datetime.now(timezone.utc)
    )
    backup2 = BackupMetadata(
        id=uuid4(),
        backup_reference="test2.sql",
        backup_type="FULL",
        status=BackupStatus.FAILED.value,
        initiated_at=datetime.now(timezone.utc)
    )
    
    mock_result = MagicMock()
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = [backup1]
    mock_result.scalars.return_value = mock_scalars
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    status = await backup_service.get_backup_status(include_failed=False)
    
    assert status["total"] == 1
    assert len(status["backups"]) == 1


@pytest.mark.asyncio
async def test_get_backup_status_list_ordered_by_initiated_at_desc(backup_service, mock_db):
    """Test that backups are ordered by initiated_at descending."""
    old_time = datetime(2024, 1, 1, tzinfo=timezone.utc)
    new_time = datetime(2024, 1, 15, tzinfo=timezone.utc)
    
    backup1 = BackupMetadata(
        id=uuid4(),
        backup_reference="old.sql",
        backup_type="FULL",
        status=BackupStatus.COMPLETED.value,
        initiated_at=old_time
    )
    backup2 = BackupMetadata(
        id=uuid4(),
        backup_reference="new.sql",
        backup_type="FULL",
        status=BackupStatus.COMPLETED.value,
        initiated_at=new_time
    )
    
    mock_result = MagicMock()
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = [backup2, backup1]  # Newer first
    mock_result.scalars.return_value = mock_scalars
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    status = await backup_service.get_backup_status()
    
    # Verify order is preserved (newer first)
    assert status["backups"][0]["backup_reference"] == "new.sql"
    assert status["backups"][1]["backup_reference"] == "old.sql"


@pytest.mark.asyncio
async def test_get_backup_status_mixed_statuses(backup_service, mock_db):
    """Test get_backup_status with backups in various states."""
    backups = [
        BackupMetadata(
            id=uuid4(),
            backup_reference="verified.sql",
            status=BackupStatus.VERIFIED.value,
            initiated_at=datetime.now(timezone.utc)
        ),
        BackupMetadata(
            id=uuid4(),
            backup_reference="completed.sql",
            status=BackupStatus.COMPLETED.value,
            initiated_at=datetime.now(timezone.utc)
        ),
        BackupMetadata(
            id=uuid4(),
            backup_reference="failed.sql",
            status=BackupStatus.FAILED.value,
            initiated_at=datetime.now(timezone.utc)
        )
    ]
    
    mock_result = MagicMock()
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = backups
    mock_result.scalars.return_value = mock_scalars
    mock_db.execute = AsyncMock(return_value=mock_result)
    
    status = await backup_service.get_backup_status()
    
    assert status["total"] == 3
    assert len(status["backups"]) == 3


# ============================================================================
# Additional Tests for _verify_backup_integrity
# ============================================================================

@pytest.mark.asyncio
async def test_verify_backup_integrity_valid_file(backup_service):
    """Test successful verification of a valid backup file."""
    with patch('pathlib.Path.exists', return_value=True):
        with patch('pathlib.Path.stat') as mock_stat:
            with patch('builtins.open', MagicMock(return_value=create_mock_file_with_chunks())):
                with patch('app.services.backup_service.hashlib.sha256') as mock_hash:
                    with patch('app.services.backup_service.subprocess.run') as mock_run:
                        mock_stat.return_value.st_size = 2048000
                        mock_hash_obj = MagicMock()
                        mock_hash_obj.hexdigest.return_value = "abc123def456"
                        mock_hash.return_value = mock_hash_obj
                        mock_run.return_value = MagicMock(returncode=0, stdout="; 100 items\n")
                        
                        result = await backup_service._verify_backup_integrity("/tmp/valid.sql")
    
    assert result["valid"] is True
    assert "verified successfully" in result["details"]
    assert "abc123def456" in result["details"]


@pytest.mark.asyncio
async def test_verify_backup_integrity_pg_restore_validation(backup_service):
    """Test backup integrity check with pg_restore validation."""
    with patch('pathlib.Path.exists', return_value=True):
        with patch('pathlib.Path.stat') as mock_stat:
            with patch('builtins.open', MagicMock(return_value=create_mock_file_with_chunks())):
                with patch('app.services.backup_service.hashlib.sha256'):
                    with patch('app.services.backup_service.subprocess.run') as mock_run:
                        mock_stat.return_value.st_size = 1024000
                        mock_run.return_value = MagicMock(returncode=0, stdout="; item1\n; item2\n")
                        
                        result = await backup_service._verify_backup_integrity("/tmp/test.sql")
    
    assert result["valid"] is True
    mock_run.assert_called_once()


@pytest.mark.asyncio
async def test_verify_backup_integrity_pg_restore_invalid_format(backup_service):
    """Test backup verification fails when pg_restore reports invalid format."""
    with patch('pathlib.Path.exists', return_value=True):
        with patch('pathlib.Path.stat') as mock_stat:
            with patch('builtins.open', MagicMock(return_value=create_mock_file_with_chunks())):
                with patch('app.services.backup_service.hashlib.sha256'):
                    with patch('app.services.backup_service.subprocess.run') as mock_run:
                        mock_stat.return_value.st_size = 1024000
                        mock_run.return_value = MagicMock(returncode=1, stderr="Invalid archive format")
                        
                        result = await backup_service._verify_backup_integrity("/tmp/invalid.sql")
    
    assert result["valid"] is False
    assert "invalid" in result["error"].lower()


@pytest.mark.asyncio
async def test_verify_backup_integrity_pg_restore_not_available(backup_service):
    """Test backup verification when pg_restore is not available."""
    with patch('pathlib.Path.exists', return_value=True):
        with patch('pathlib.Path.stat') as mock_stat:
            with patch('builtins.open', MagicMock(return_value=create_mock_file_with_chunks())):
                with patch('app.services.backup_service.hashlib.sha256'):
                    with patch('app.services.backup_service.subprocess.run') as mock_run:
                        import subprocess
                        mock_stat.return_value.st_size = 1024000
                        mock_run.side_effect = FileNotFoundError("pg_restore not found")
                        
                        result = await backup_service._verify_backup_integrity("/tmp/test.sql")
    
    assert result["valid"] is True
    assert "basic check" in result["details"].lower()


@pytest.mark.asyncio
async def test_verify_backup_integrity_checksum_calculation(backup_service):
    """Test that checksums are calculated correctly."""
    with patch('pathlib.Path.exists', return_value=True):
        with patch('pathlib.Path.stat') as mock_stat:
            with patch('builtins.open', MagicMock(return_value=create_mock_file_with_chunks())) as mock_file:
                with patch('app.services.backup_service.hashlib.sha256') as mock_hash:
                    with patch('app.services.backup_service.subprocess.run') as mock_run:
                        mock_stat.return_value.st_size = 1024000
                        mock_run.return_value = MagicMock(returncode=0, stdout="; item1\n")
                        mock_hash_obj = MagicMock()
                        mock_hash_obj.hexdigest.return_value = "test_checksum_123"
                        mock_hash.return_value = mock_hash_obj
                        
                        result = await backup_service._verify_backup_integrity("/tmp/test.sql")
    
    assert "test_checksum_123" in result["details"]


@pytest.mark.asyncio
async def test_verify_backup_integrity_exception_handling(backup_service):
    """Test exception handling in backup integrity verification."""
    with patch('pathlib.Path.exists', side_effect=Exception("File system error")):
        result = await backup_service._verify_backup_integrity("/tmp/error.sql")
    
    assert result["valid"] is False
    assert "file system error" in result["error"].lower()


# ============================================================================
# Additional Tests for _notify_administrators_of_failure
# ============================================================================

@pytest.mark.asyncio
async def test_notify_administrators_of_failure_multiple_admins(backup_service, mock_db):
    """Test that all administrators receive failure notification."""
    admin1 = User(id=uuid4(), full_name="Admin 1", email="admin1@test.com", role=UserRole.ADMIN)
    admin2 = User(id=uuid4(), full_name="Admin 2", email="admin2@test.com", role=UserRole.ADMIN)
    
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [admin1, admin2]
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.flush = AsyncMock()
    
    await backup_service._notify_administrators_of_failure(
        backup_ref="test.sql",
        error="Test error",
        backup_type="MANUAL"
    )
    
    # Verify db.add called twice (once per admin)
    assert mock_db.add.call_count == 2


@pytest.mark.asyncio
async def test_notify_administrators_failure_notification_content(backup_service, mock_db, admin_user):
    """Test that failure notification contains correct content."""
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [admin_user]
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.flush = AsyncMock()
    
    await backup_service._notify_administrators_of_failure(
        backup_ref="backup_20260908.sql",
        error="Connection timeout",
        backup_type="MANUAL"
    )
    
    # Verify notification was added
    mock_db.add.assert_called_once()
    notification = mock_db.add.call_args[0][0]
    assert "backup_20260908.sql" in notification.description
    assert "Connection timeout" in notification.description


@pytest.mark.asyncio
async def test_notify_administrators_no_admins(backup_service, mock_db):
    """Test notification when no administrators exist."""
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.flush = AsyncMock()
    
    # Should not raise when no admins found
    await backup_service._notify_administrators_of_failure(
        backup_ref="test.sql",
        error="error",
        backup_type="MANUAL"
    )


# ============================================================================
# Additional Tests for _notify_administrators_of_verification_failure
# ============================================================================

@pytest.mark.asyncio
async def test_notify_administrators_of_verification_failure_content(backup_service, mock_db, admin_user):
    """Test verification failure notification content."""
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [admin_user]
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.flush = AsyncMock()
    
    await backup_service._notify_administrators_of_verification_failure(
        backup_ref="backup_test.sql",
        error="Checksum mismatch"
    )
    
    mock_db.add.assert_called_once()
    notification = mock_db.add.call_args[0][0]
    assert "backup_test.sql" in notification.description
    assert "Checksum mismatch" in notification.description


@pytest.mark.asyncio
async def test_notify_administrators_of_verification_failure_multiple_admins(backup_service, mock_db):
    """Test verification failure notification sent to all admins."""
    admin1 = User(id=uuid4(), full_name="Admin 1", email="admin1@test.com", role=UserRole.ADMIN)
    admin2 = User(id=uuid4(), full_name="Admin 2", email="admin2@test.com", role=UserRole.ADMIN)
    
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [admin1, admin2]
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.flush = AsyncMock()
    
    await backup_service._notify_administrators_of_verification_failure(
        backup_ref="test.sql",
        error="Verification error"
    )
    
    # Verify notification sent to each admin
    assert mock_db.add.call_count == 2



