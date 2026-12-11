"""Backup Metadata model for backup management and recovery."""
from sqlalchemy import Column, String, Text, Boolean, Integer, BigInteger, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.types import DateTime
import uuid
import enum

from app.core.database import Base


class BackupStatus(str, enum.Enum):
    """Backup status enum."""
    INITIATED = "INITIATED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    VERIFIED = "VERIFIED"
    VERIFICATION_FAILED = "VERIFICATION_FAILED"


class BackupMetadata(Base):
    """
    Backup Metadata records for backup management and recovery operations.
    
    Per M23: Tracks backup lifecycle, verification status, and recovery information.
    """
    __tablename__ = "backup_metadata"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Backup identification
    backup_reference = Column(String(255), nullable=False, unique=True, index=True,
                             comment="External backup identifier or file path")
    backup_type = Column(String(50), nullable=False, default="FULL",
                        comment="Backup type (FULL, INCREMENTAL, etc.)")
    
    # Backup status
    status = Column(String(50), nullable=False, index=True,
                   comment="Current backup status")
    
    # Backup metadata
    backup_size_bytes = Column(BigInteger, nullable=True,
                              comment="Size of backup in bytes")
    
    # Verification
    verified = Column(Boolean, nullable=False, default=False, index=True,
                     comment="Whether backup has been verified")
    verification_timestamp = Column(DateTime(timezone=True), nullable=True,
                                   comment="When verification was performed")
    verification_details = Column(Text, nullable=True,
                                 comment="Verification result details")
    
    # Failure information
    failure_reason = Column(Text, nullable=True,
                           comment="Reason for backup or verification failure")
    
    # Administrative tracking
    initiated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True,
                         comment="Administrator who initiated manual backup")
    
    # Timestamps
    initiated_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True,
                         comment="When backup was initiated")
    completed_at = Column(DateTime(timezone=True), nullable=True,
                         comment="When backup completed")
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    def __repr__(self):
        return f"<BackupMetadata {self.id}: {self.backup_reference} - {self.status}>"
