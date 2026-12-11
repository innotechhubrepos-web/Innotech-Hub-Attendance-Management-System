"""Member Device model for device registration and tracking."""
from sqlalchemy import Column, String, ForeignKey, Boolean, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.types import DateTime
import uuid

from app.core.database import Base


class MemberDevice(Base):
    """
    Member Device registration for synchronization security.
    
    Tracks devices used by members for offline synchronization to prevent
    unauthorized device usage and cross-member device sharing.
    
    Implements implicit registration: devices are automatically registered
    on first valid synchronization attempt.
    """
    __tablename__ = "member_devices"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    member_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    device_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    first_seen = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_seen = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    is_active = Column(Boolean, nullable=False, default=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Enforce uniqueness: one device belongs to exactly one member
    __table_args__ = (
        UniqueConstraint('member_id', 'device_id', name='uq_member_device'),
        Index('ix_member_devices_member_device', 'member_id', 'device_id'),
    )

    def __repr__(self):
        return f"<MemberDevice {self.id}: member={self.member_id}, device={self.device_id}, active={self.is_active}>"
