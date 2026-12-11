"""M23 Backup & Recovery Integration Tests."""

import pytest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from uuid import uuid4
from unittest.mock import Mock, patch, MagicMock
import subprocess

from app.services.backup_service import BackupService
from app.models.backup_metadata import BackupMetadata, BackupStatus
from app.models.user import User, UserRole
from app.models.activity_history import ActivityHistory, HistoryCategory
from sqlalchemy import select


# ============================================================================
# M23 Testing: Manual Backup Execution
# ============================================================================

@pytest.mark.asyncio
async def test_manual_backup_execution_success(test_db, test_admin_user, tmp_path, monkeypatch):
    """M23 Testing: Test manual backup execution succeeds."""
    monkeypatch.setattr("app.core.config.settings.BACKUP_DIRECTORY", str(tmp_path))
    monkeypatch.setattr("app.core.config.settings.BACKUP_AUTO_VERIFY", False)
    
    # Mock pg_dump subprocess
    mock_process = Mock()
    mock_process.returncode = 0
    mock_process.stderr = ""
    
    with patch('subprocess.run', return_value=mock_process):
        # Create fake backup file
        service = BackupService(test_db)
        
        # Manually create the backup file that pg_dump would create
        with patch.object(service, '_execute_pg_dump', return_value=(True, 1024, None)):
            metadata = await service.execute_manual_backup(initiated_by=test_admin_user.id)
    
    assert metadata.status == BackupStatus.COMPLETED.value
    assert metadata.backup_size_bytes == 1024
    assert metadata.initiated_by == test_admin_user.id
    assert metadata.completed_at is not None


@pytest.mark.asyncio
async def test_manual_backup_execution_failure(test_db, test_admin_user, tmp_path, monkeypatch):
    """M23 Testing: Test manual backup execution handles failure."""
    monkeypatch.setattr("app.core.config.settings.BACKUP_DIRECTORY", str(tmp_path))
    
    service = BackupService(test_db)
    
    # Mock pg_dump failure
    with patch.object(service, '_execute_pg_dump', return_value=(False, None, "pg_dump failed")):
        metadata = await service.execute_manual_backup(initiated_by=test_admin_user.id)
    
    assert metadata.status == BackupStatus.FAILED.value
    assert metadata.failure_reason == "pg_dump failed"
    assert metadata.backup_size_bytes is None


# ============================================================================
# M23 Testing: Scheduled Backup Execution
# ============================================================================

@pytest.mark.asyncio
async def test_scheduled_backup_execution_success(test_db, tmp_path, monkeypatch):
    """M23 Testing: Test scheduled backup execution succeeds."""
    monkeypatch.setattr("app.core.config.settings.BACKUP_DIRECTORY", str(tmp_path))
    monkeypatch.setattr("app.core.config.settings.BACKUP_AUTO_VERIFY", False)
    
    service = BackupService(test_db)
    
    with patch.object(service, '_execute_pg_dump', return_value=(True, 2048, None)):
        metadata = await service.execute_scheduled_backup()
    
    assert metadata.status == BackupStatus.COMPLETED.value
    assert metadata.backup_size_bytes == 2048
    assert metadata.initiated_by is None  # Scheduled backups have no initiator
    assert metadata.completed_at is not None
    assert "scheduled_backup_" in metadata.backup_reference


@pytest.mark.asyncio
async def test_scheduled_backup_execution_failure(test_db, tmp_path, monkeypatch):
    """M23 Testing: Test scheduled backup execution handles failure."""
    monkeypatch.setattr("app.core.config.settings.BACKUP_DIRECTORY", str(tmp_path))
    
    service = BackupService(test_db)
    
    with patch.object(service, '_execute_pg_dump', return_value=(False, None, "Database connection failed")):
        metadata = await service.execute_scheduled_backup()
    
    assert metadata.status == BackupStatus.FAILED.value
    assert "Database connection failed" in metadata.failure_reason


# ============================================================================
# M23 Testing: Backup Verification
# ============================================================================

@pytest.mark.asyncio
async def test_backup_verification_success(test_db, tmp_path, monkeypatch):
    """M23 Testing: Test backup verification succeeds."""
    monkeypatch.setattr("app.core.config.settings.BACKUP_DIRECTORY", str(tmp_path))
    
    # Create a backup metadata record
    metadata = BackupMetadata(
        backup_reference="test_backup.sql",
        backup_type="FULL",
        status=BackupStatus.COMPLETED.value,
        backup_size_bytes=1024,
        verified=False
    )
    test_db.add(metadata)
    await test_db.commit()
    
    service = BackupService(test_db)
    
    # Mock successful verification
    with patch.object(service, '_verify_backup_integrity', return_value={
        "valid": True,
        "details": "Backup verified successfully"
    }):
        result = await service.verify_backup(metadata.id)
    
    assert result is True
    
    # Verify metadata was updated
    await test_db.refresh(metadata)
    assert metadata.verified is True
    assert metadata.status == BackupStatus.VERIFIED.value
    assert metadata.verification_timestamp is not None


@pytest.mark.asyncio
async def test_backup_verification_failure(test_db, tmp_path, monkeypatch):
    """M23 Testing: Test backup verification detects corrupt backup."""
    monkeypatch.setattr("app.core.config.settings.BACKUP_DIRECTORY", str(tmp_path))
    
    metadata = BackupMetadata(
        backup_reference="corrupt_backup.sql",
        backup_type="FULL",
        status=BackupStatus.COMPLETED.value,
        backup_size_bytes=1024,
        verified=False
    )
    test_db.add(metadata)
    await test_db.commit()
    
    service = BackupService(test_db)
    
    # Mock verification failure
    with patch.object(service, '_verify_backup_integrity', return_value={
        "valid": False,
        "error": "Backup file format is invalid",
        "details": "pg_restore failed"
    }):
        result = await service.verify_backup(metadata.id)
    
    assert result is False
    
    # Verify metadata reflects failure
    await test_db.refresh(metadata)
    assert metadata.verified is False
    assert metadata.status == BackupStatus.VERIFICATION_FAILED.value
    assert "Backup file format is invalid" in metadata.failure_reason


# ============================================================================
# M23 Testing: Backup Failure Handling
# ============================================================================

@pytest.mark.asyncio
async def test_backup_failure_notification(test_db, test_admin_user, tmp_path, monkeypatch):
    """M23 Testing: Test backup failure triggers administrator notification."""
    monkeypatch.setattr("app.core.config.settings.BACKUP_DIRECTORY", str(tmp_path))
    
    service = BackupService(test_db)
    
    with patch.object(service, '_execute_pg_dump', return_value=(False, None, "pg_dump command not found")):
        await service.execute_manual_backup(initiated_by=test_admin_user.id)
    
    # Verify notification was created
    result = await test_db.execute(
        select(ActivityHistory).where(
            ActivityHistory.user_id == test_admin_user.id,
            ActivityHistory.category == HistoryCategory.NOTIFICATION
        )
    )
    notification = result.scalar_one_or_none()
    
    assert notification is not None
    assert "Backup Failed" in notification.title
    assert "pg_dump command not found" in notification.description
    assert notification.extra_data["notification_type"] == "BACKUP_FAILURE"


@pytest.mark.asyncio
async def test_verification_failure_notification(test_db, test_admin_user, tmp_path, monkeypatch):
    """M23 Testing: Test verification failure triggers administrator notification."""
    monkeypatch.setattr("app.core.config.settings.BACKUP_DIRECTORY", str(tmp_path))
    
    metadata = BackupMetadata(
        backup_reference="test_backup.sql",
        backup_type="FULL",
        status=BackupStatus.COMPLETED.value,
        backup_size_bytes=1024,
        verified=False
    )
    test_db.add(metadata)
    await test_db.commit()
    
    service = BackupService(test_db)
    
    with patch.object(service, '_verify_backup_integrity', return_value={
        "valid": False,
        "error": "Checksum mismatch",
        "details": "Backup may be corrupted"
    }):
        await service.verify_backup(metadata.id)
    
    # Verify notification
    result = await test_db.execute(
        select(ActivityHistory).where(
            ActivityHistory.user_id == test_admin_user.id,
            ActivityHistory.category == HistoryCategory.NOTIFICATION
        )
    )
    notification = result.scalar_one_or_none()
    
    assert notification is not None
    assert "Verification Failed" in notification.title
    assert notification.extra_data["notification_type"] == "BACKUP_VERIFICATION_FAILURE"


# ============================================================================
# M23 Testing: Backup Metadata Persistence
# ============================================================================

@pytest.mark.asyncio
async def test_backup_metadata_persistence(test_db, tmp_path, monkeypatch):
    """M23 Testing: Test backup metadata is persisted correctly."""
    monkeypatch.setattr("app.core.config.settings.BACKUP_DIRECTORY", str(tmp_path))
    monkeypatch.setattr("app.core.config.settings.BACKUP_AUTO_VERIFY", False)
    
    service = BackupService(test_db)
    
    with patch.object(service, '_execute_pg_dump', return_value=(True, 4096, None)):
        metadata = await service.execute_manual_backup()
    
    # Verify metadata persisted
    result = await test_db.execute(
        select(BackupMetadata).where(BackupMetadata.id == metadata.id)
    )
    persisted = result.scalar_one()
    
    assert persisted.backup_reference == metadata.backup_reference
    assert persisted.status == BackupStatus.COMPLETED.value
    assert persisted.backup_size_bytes == 4096
    assert persisted.initiated_at is not None
    assert persisted.completed_at is not None


@pytest.mark.asyncio
async def test_get_backup_status(test_db, tmp_path, monkeypatch):
    """M23 Testing: Test backup status retrieval."""
    monkeypatch.setattr("app.core.config.settings.BACKUP_DIRECTORY", str(tmp_path))
    
    # Create multiple backup records
    backup1 = BackupMetadata(
        backup_reference="backup1.sql",
        backup_type="FULL",
        status=BackupStatus.VERIFIED.value,
        verified=True,
        backup_size_bytes=1024
    )
    backup2 = BackupMetadata(
        backup_reference="backup2.sql",
        backup_type="FULL",
        status=BackupStatus.FAILED.value,
        verified=False,
        failure_reason="Test failure"
    )
    test_db.add(backup1)
    test_db.add(backup2)
    await test_db.commit()
    
    service = BackupService(test_db)
    
    # Get all backups
    status = await service.get_backup_status()
    assert status["total"] >= 2
    assert any(b["backup_reference"] == "backup1.sql" for b in status["backups"])
    
    # Get specific backup
    specific_status = await service.get_backup_status(backup_id=backup1.id)
    assert specific_status["backup_reference"] == "backup1.sql"
    assert specific_status["verified"] is True


# ============================================================================
# M23 Recovery: Preserve Previously Verified Backups
# ============================================================================

@pytest.mark.asyncio
async def test_preserve_verified_backups_on_new_failure(test_db, tmp_path, monkeypatch):
    """M23 Recovery: Test previously verified backups remain preserved when newer backup fails."""
    monkeypatch.setattr("app.core.config.settings.BACKUP_DIRECTORY", str(tmp_path))
    monkeypatch.setattr("app.core.config.settings.BACKUP_AUTO_VERIFY", False)
    
    # Create verified backup
    verified_backup = BackupMetadata(
        backup_reference="verified_backup.sql",
        backup_type="FULL",
        status=BackupStatus.VERIFIED.value,
        verified=True,
        backup_size_bytes=2048,
        verification_timestamp=datetime.now(timezone.utc)
    )
    test_db.add(verified_backup)
    await test_db.commit()
    
    # Create new backup that fails
    service = BackupService(test_db)
    with patch.object(service, '_execute_pg_dump', return_value=(False, None, "New backup failed")):
        failed_backup = await service.execute_manual_backup()
    
    # Verify old backup remains verified and unchanged
    await test_db.refresh(verified_backup)
    assert verified_backup.status == BackupStatus.VERIFIED.value
    assert verified_backup.verified is True
    assert verified_backup.verification_timestamp is not None
    
    # Verify new backup shows failure
    assert failed_backup.status == BackupStatus.FAILED.value
    assert failed_backup.verified is False


@pytest.mark.asyncio
async def test_preserve_verified_backup_on_verification_failure(test_db, tmp_path, monkeypatch):
    """M23 Recovery: Test verified backup preserved when newer backup fails verification."""
    monkeypatch.setattr("app.core.config.settings.BACKUP_DIRECTORY", str(tmp_path))
    
    # Create first verified backup
    verified_backup = BackupMetadata(
        backup_reference="verified_backup.sql",
        backup_type="FULL",
        status=BackupStatus.VERIFIED.value,
        verified=True,
        backup_size_bytes=2048,
        verification_timestamp=datetime.now(timezone.utc) - timedelta(hours=1)
    )
    test_db.add(verified_backup)
    await test_db.commit()
    
    # Create new backup that completes but fails verification
    new_backup = BackupMetadata(
        backup_reference="new_backup.sql",
        backup_type="FULL",
        status=BackupStatus.COMPLETED.value,
        verified=False,
        backup_size_bytes=1024
    )
    test_db.add(new_backup)
    await test_db.commit()
    
    service = BackupService(test_db)
    
    # Fail verification of new backup
    with patch.object(service, '_verify_backup_integrity', return_value={
        "valid": False,
        "error": "Corrupt backup",
        "details": "Failed integrity check"
    }):
        result = await service.verify_backup(new_backup.id)
    
    assert result is False
    
    # Verify old backup remains verified
    await test_db.refresh(verified_backup)
    assert verified_backup.status == BackupStatus.VERIFIED.value
    assert verified_backup.verified is True
    
    # Verify new backup shows verification failure
    await test_db.refresh(new_backup)
    assert new_backup.status == BackupStatus.VERIFICATION_FAILED.value
    assert new_backup.verified is False
