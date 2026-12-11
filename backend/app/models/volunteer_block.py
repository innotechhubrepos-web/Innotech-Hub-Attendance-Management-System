"""Volunteer Block model for managing participant restrictions."""

from sqlalchemy import Column, String, Text, ForeignKey, DateTime, Enum as SQLEnum, Index, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from app.core.database import Base


class BlockStatus(str, enum.Enum):
    """Volunteer block status per API Contract."""
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    REMOVED = "REMOVED"


class VolunteerBlock(Base):
    """
    Volunteer block for restricting participation after policy violations.
    
    Per API Contract:
    - A volunteer can have only one ACTIVE block at a time
    - Active blocks prevent event registration and check-in
    - New blocks are created by attendance and presence policy violations
    - By default, a block lasts for three eligible club-organized events
    - After each eligible event, remaining block count decreases automatically
    - When remaining count reaches zero, status changes to COMPLETED
    - Administrators may remove a block at any time, changing status to REMOVED
    - All block actions are recorded in audit history
    """
    __tablename__ = "volunteer_blocks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    volunteer_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    status = Column(SQLEnum(BlockStatus), nullable=False, server_default="ACTIVE", index=True)
    reason = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Block duration management
    blocked_events_initial = Column(Integer, nullable=False, server_default="3")
    blocked_events_remaining = Column(Integer, nullable=False, server_default="3")
    
    # Administrative tracking
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, comment="Admin who created block")
    removed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, comment="Admin who removed block")
    removal_reason = Column(Text, nullable=True, comment="Reason for removal if status=REMOVED")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    completed_at = Column(DateTime(timezone=True), nullable=True, comment="When status changed to COMPLETED")
    removed_at = Column(DateTime(timezone=True), nullable=True, comment="When status changed to REMOVED")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    volunteer = relationship("User", foreign_keys=[volunteer_id], back_populates="volunteer_blocks")
    admin_created = relationship("User", foreign_keys=[created_by], primaryjoin="VolunteerBlock.created_by == User.id")
    admin_removed = relationship("User", foreign_keys=[removed_by], primaryjoin="VolunteerBlock.removed_by == User.id")

    __table_args__ = (
        Index("idx_volunteer_blocks_volunteer", "volunteer_id"),
        Index("idx_volunteer_blocks_status", "status"),
        Index("idx_volunteer_blocks_created", "created_at"),
        # Unique constraint: one ACTIVE block per volunteer
        Index(
            "idx_one_active_per_volunteer",
            "volunteer_id",
            unique=True,
            postgresql_where=(status == "ACTIVE")
        ),
    )

    def __repr__(self):
        return f"<VolunteerBlock(id={self.id}, volunteer_id={self.volunteer_id}, status={self.status}, remaining={self.blocked_events_remaining})>"
