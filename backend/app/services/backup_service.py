"""Backup Service - M23 Backup & Recovery implementation."""

import os
import subprocess
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional, List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.backup_metadata import BackupMetadata, BackupStatus
from app.models.activity_history import ActivityHistory, HistoryCategory, ActivityType
from app.models.user import User, UserRole
from app.core.config import settings


class BackupService:
    """
    Backup Service for database backup and recovery operations.
    
    M23 Implementation:
    - Manual backup execution
    - Scheduled backup execution  
    - Backup verification
    - Backup status retrieval
    - Metadata persistence
    - Recovery safety (preserve verified backups)
    - Administrator notifications
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.backup_dir = Path(settings.BACKUP_DIRECTORY)
    
    async def execute_manual_backup(
        self,
        initiated_by: Optional[UUID] = None
    ) -> BackupMetadata:
        """Execute a manual backup operation."""
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_reference = f"manual_backup_{timestamp}.sql"
        backup_path = self.backup_dir / backup_reference
        
        metadata = BackupMetadata(
            backup_reference=str(backup_reference),
            backup_type="FULL",
            status=BackupStatus.INITIATED.value,
            initiated_by=initiated_by,
            verified=False
        )
        self.db.add(metadata)
        await self.db.flush()
        
        try:
            metadata.status = BackupStatus.IN_PROGRESS.value
            await self.db.flush()
            
            success, size, error = await self._execute_pg_dump(str(backup_path))
            
            if not success:
                metadata.status = BackupStatus.FAILED.value
                metadata.failure_reason = error
                metadata.completed_at = datetime.now(timezone.utc)
                await self.db.commit()
                await self._notify_administrators_of_failure(
                    backup_ref=backup_reference,
                    error=error,
                    backup_type="MANUAL"
                )
                return metadata
            
            metadata.status = BackupStatus.COMPLETED.value
            metadata.backup_size_bytes = size
            metadata.completed_at = datetime.now(timezone.utc)
            await self.db.flush()
            
            if settings.BACKUP_AUTO_VERIFY:
                await self.verify_backup(metadata.id)
            
            await self.db.commit()
            await self._record_backup_audit(
                backup_id=metadata.id,
                action="BACKUP_CREATED",
                initiated_by=initiated_by
            )
            
            return metadata
            
        except Exception as e:
            metadata.status = BackupStatus.FAILED.value
            metadata.failure_reason = f"Unexpected error: {str(e)}"
            metadata.completed_at = datetime.now(timezone.utc)
            await self.db.commit()
            await self._notify_administrators_of_failure(
                backup_ref=backup_reference,
                error=str(e),
                backup_type="MANUAL"
            )
            raise
    
    async def execute_scheduled_backup(self) -> BackupMetadata:
        """Execute a scheduled backup operation."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_reference = f"scheduled_backup_{timestamp}.sql"
        backup_path = self.backup_dir / backup_reference
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        metadata = BackupMetadata(
            backup_reference=str(backup_reference),
            backup_type="FULL",
            status=BackupStatus.INITIATED.value,
            initiated_by=None,
            verified=False
        )
        self.db.add(metadata)
        await self.db.flush()
        
        try:
            metadata.status = BackupStatus.IN_PROGRESS.value
            await self.db.flush()
            
            success, size, error = await self._execute_pg_dump(str(backup_path))
            
            if not success:
                metadata.status = BackupStatus.FAILED.value
                metadata.failure_reason = error
                metadata.completed_at = datetime.now(timezone.utc)
                await self.db.commit()
                await self._notify_administrators_of_failure(backup_ref=backup_reference, error=error, backup_type="SCHEDULED")
                return metadata
            
            metadata.status = BackupStatus.COMPLETED.value
            metadata.backup_size_bytes = size
            metadata.completed_at = datetime.now(timezone.utc)
            await self.db.flush()
            
            if settings.BACKUP_AUTO_VERIFY:
                await self.verify_backup(metadata.id)
            
            await self.db.commit()
            await self._record_backup_audit(backup_id=metadata.id, action="SCHEDULED_BACKUP_CREATED", initiated_by=None)
            return metadata
        except Exception as e:
            metadata.status = BackupStatus.FAILED.value
            metadata.failure_reason = f"Unexpected error: {str(e)}"
            metadata.completed_at = datetime.now(timezone.utc)
            await self.db.commit()
            await self._notify_administrators_of_failure(backup_ref=backup_reference, error=str(e), backup_type="SCHEDULED")
            raise
    
    async def verify_backup(self, backup_id: UUID) -> bool:
        """Verify backup integrity."""
        result = await self.db.execute(select(BackupMetadata).where(BackupMetadata.id == backup_id))
        metadata = result.scalar_one_or_none()
        
        if not metadata:
            raise ValueError(f"Backup {backup_id} not found")
        if metadata.status != BackupStatus.COMPLETED.value:
            raise ValueError(f"Cannot verify backup in status: {metadata.status}")
        
        backup_path = self.backup_dir / metadata.backup_reference
        
        try:
            verification_result = await self._verify_backup_integrity(str(backup_path))
            
            if verification_result["valid"]:
                metadata.verified = True
                metadata.status = BackupStatus.VERIFIED.value
                metadata.verification_timestamp = datetime.now(timezone.utc)
                metadata.verification_details = verification_result["details"]
                await self.db.commit()
                await self._record_backup_audit(backup_id=backup_id, action="BACKUP_VERIFIED", initiated_by=None)
                return True
            else:
                metadata.status = BackupStatus.VERIFICATION_FAILED.value
                metadata.verification_timestamp = datetime.now(timezone.utc)
                metadata.verification_details = verification_result["details"]
                metadata.failure_reason = verification_result.get("error", "Verification failed")
                await self.db.commit()
                await self._notify_administrators_of_verification_failure(
                    backup_ref=metadata.backup_reference,
                    error=verification_result.get("error", "Unknown verification failure")
                )
                await self._record_backup_audit(backup_id=backup_id, action="BACKUP_VERIFICATION_FAILED", initiated_by=None)
                return False
        except Exception as e:
            metadata.status = BackupStatus.VERIFICATION_FAILED.value
            metadata.verification_timestamp = datetime.now(timezone.utc)
            metadata.failure_reason = f"Verification error: {str(e)}"
            await self.db.commit()
            await self._notify_administrators_of_verification_failure(backup_ref=metadata.backup_reference, error=str(e))
            return False
    
    async def get_backup_status(self, backup_id: Optional[UUID] = None, include_failed: bool = True) -> Dict[str, Any]:
        """Get backup status information."""
        if backup_id:
            result = await self.db.execute(select(BackupMetadata).where(BackupMetadata.id == backup_id))
            metadata = result.scalar_one_or_none()
            if not metadata:
                return {"error": "Backup not found"}
            return {
                "id": str(metadata.id),
                "backup_reference": metadata.backup_reference,
                "backup_type": metadata.backup_type,
                "status": metadata.status,
                "verified": metadata.verified,
                "backup_size_bytes": metadata.backup_size_bytes,
                "initiated_at": metadata.initiated_at.isoformat(),
                "completed_at": metadata.completed_at.isoformat() if metadata.completed_at else None,
                "verification_timestamp": metadata.verification_timestamp.isoformat() if metadata.verification_timestamp else None,
                "failure_reason": metadata.failure_reason
            }
        else:
            query = select(BackupMetadata).order_by(BackupMetadata.initiated_at.desc())
            if not include_failed:
                query = query.where(BackupMetadata.status.notin_([BackupStatus.FAILED.value, BackupStatus.VERIFICATION_FAILED.value]))
            result = await self.db.execute(query)
            backups = result.scalars().all()
            return {
                "total": len(backups),
                "backups": [
                    {
                        "id": str(b.id),
                        "backup_reference": b.backup_reference,
                        "status": b.status,
                        "verified": b.verified,
                        "initiated_at": b.initiated_at.isoformat(),
                        "completed_at": b.completed_at.isoformat() if b.completed_at else None
                    }
                    for b in backups
                ]
            }
    
    async def _execute_pg_dump(self, backup_path: str):
        """Execute PostgreSQL pg_dump command safely."""
        try:
            db_url = settings.DATABASE_URL
            cmd = ["pg_dump", "--file", backup_path, "--format", "custom", "--verbose", db_url]
            process = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if process.returncode != 0:
                error_msg = process.stderr or "pg_dump failed with no error output"
                return False, None, error_msg
            
            backup_file = Path(backup_path)
            if not backup_file.exists():
                return False, None, "Backup file was not created"
            
            file_size = backup_file.stat().st_size
            if file_size == 0:
                return False, None, "Backup file is empty"
            
            return True, file_size, None
        except subprocess.TimeoutExpired:
            return False, None, "Backup operation timed out"
        except FileNotFoundError:
            return False, None, "pg_dump command not found. Ensure PostgreSQL client tools are installed."
        except Exception as e:
            return False, None, f"Backup execution error: {str(e)}"
    
    async def _verify_backup_integrity(self, backup_path: str) -> Dict[str, Any]:
        """Verify backup file integrity."""
        try:
            backup_file = Path(backup_path)
            if not backup_file.exists():
                return {"valid": False, "error": "Backup file not found", "details": f"File {backup_path} does not exist"}
            
            file_size = backup_file.stat().st_size
            if file_size == 0:
                return {"valid": False, "error": "Backup file is empty", "details": "File size is 0 bytes"}
            
            sha256_hash = hashlib.sha256()
            with open(backup_path, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            checksum = sha256_hash.hexdigest()
            
            try:
                cmd = ["pg_restore", "--list", backup_path]
                process = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                
                if process.returncode != 0:
                    return {"valid": False, "error": "Backup file format is invalid", "details": process.stderr or "pg_restore --list failed"}
                
                items_count = len([line for line in process.stdout.split('\n') if line.strip() and not line.startswith(';')])
                return {"valid": True, "details": f"Backup verified successfully. Size: {file_size} bytes, SHA256: {checksum}, Items: {items_count}"}
            except FileNotFoundError:
                return {"valid": True, "details": f"Backup verified (basic check). Size: {file_size} bytes, SHA256: {checksum}. Note: pg_restore not available for full verification."}
        except Exception as e:
            return {"valid": False, "error": f"Verification failed: {str(e)}", "details": str(e)}
    
    async def _notify_administrators_of_failure(self, backup_ref: str, error: str, backup_type: str):
        """Notify administrators of backup failure."""
        try:
            result = await self.db.execute(select(User).where(User.role == UserRole.ADMIN))
            administrators = result.scalars().all()
            
            for admin in administrators:
                notification = ActivityHistory(
                    user_id=admin.id,
                    category=HistoryCategory.NOTIFICATION,
                    activity_type=ActivityType.NOTIFICATION_SENT,
                    title=f"Backup Failed: {backup_type}",
                    description=f"Backup {backup_ref} failed: {error}",
                    extra_data={
                        "backup_reference": backup_ref,
                        "error": error,
                        "backup_type": backup_type,
                        "notification_type": "BACKUP_FAILURE"
                    }
                )
                self.db.add(notification)
            
            await self.db.flush()
        except Exception as e:
            print(f"Failed to send administrator notifications: {e}")
    
    async def _notify_administrators_of_verification_failure(self, backup_ref: str, error: str):
        """Notify administrators of backup verification failure."""
        try:
            result = await self.db.execute(select(User).where(User.role == UserRole.ADMIN))
            administrators = result.scalars().all()
            
            for admin in administrators:
                notification = ActivityHistory(
                    user_id=admin.id,
                    category=HistoryCategory.NOTIFICATION,
                    activity_type=ActivityType.NOTIFICATION_SENT,
                    title="Backup Verification Failed",
                    description=f"Backup {backup_ref} verification failed: {error}",
                    extra_data={
                        "backup_reference": backup_ref,
                        "error": error,
                        "notification_type": "BACKUP_VERIFICATION_FAILURE"
                    }
                )
                self.db.add(notification)
            
            await self.db.flush()
        except Exception as e:
            print(f"Failed to send verification failure notifications: {e}")
    
    async def _record_backup_audit(self, backup_id: UUID, action: str, initiated_by: Optional[UUID]):
        """Record backup operations in audit log."""
        try:
            from app.services.audit_log_service import AuditLogService
            audit_service = AuditLogService(self.db)
            await audit_service.record_event(
                actor_id=initiated_by,
                action=action,
                entity_type="BACKUP",
                entity_id=backup_id,
                description=f"Backup operation: {action}",
                previous_values=None,
                new_values={"backup_id": str(backup_id)},
                retention_days=730
            )
        except Exception as e:
            print(f"Failed to record backup audit: {e}")
