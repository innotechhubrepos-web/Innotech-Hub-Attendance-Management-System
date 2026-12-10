"""Activity Assignment model."""

import enum
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Enum as SQLEnum, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class AssignmentStatus(str, enum.Enum):
    """Assignment lifecycle status."""
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    UNDER_REVIEW = "UNDER_REVIEW"
    VERIFIED = "VERIFIED"
    NEEDS_CHANGES = "NEEDS_CHANGES"


class AssignmentSource(str, enum.Enum):
    """Source of assignment origin."""
    ADMIN_ASSIGNED = "ADMIN_ASSIGNED"
    VOLUNTEER_SELECTED = "VOLUNTEER_SELECTED"


class ActivityAssignment(Base):
    """
    Activity assignment to a volunteer.
    
    Represents one volunteer's assignment for a specific activity.
    Maintains execution status, progress, and completion history.
    """
    __tablename__ = "activity_assignments"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign keys
    activity_id = Column(UUID(as_uuid=True), ForeignKey("activities.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    assigned_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Assignment source
    source = Column(
        SQLEnum(AssignmentSource, name="assignment_source"),
        nullable=False,
        default=AssignmentSource.ADMIN_ASSIGNED,
        server_default=None
    )
    
    # Status
    status = Column(
        SQLEnum(AssignmentStatus, name="assignment_status"),
        nullable=False,
        default=AssignmentStatus.ASSIGNED,
        server_default="ASSIGNED"
    )
    
    # Lifecycle timestamps
    started_at = Column(DateTime(timezone=True), nullable=True)
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    
    # Audit timestamps
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    activity = relationship("Activity", foreign_keys=[activity_id], back_populates="assignments")
    member = relationship("User", foreign_keys=[user_id])
    assigner = relationship("User", foreign_keys=[assigned_by])
    progress_updates = relationship("ProgressUpdate", back_populates="assignment", cascade="all, delete-orphan")
    reviews = relationship("Review", foreign_keys="[Review.assignment_id]", cascade="all, delete-orphan")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint("activity_id", "user_id", name="uq_activity_assignment"),
    )
    
    def __init__(self, **kwargs):
        """Initialize assignment with source default if not provided."""
        if 'source' not in kwargs:
            kwargs['source'] = AssignmentSource.ADMIN_ASSIGNED
        super().__init__(**kwargs)
