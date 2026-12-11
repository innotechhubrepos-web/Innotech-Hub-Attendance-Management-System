"""Activity Review model."""

import enum
from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Enum as SQLEnum, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class ReviewDecision(str, enum.Enum):
    """Review decision outcomes."""
    VERIFIED = "VERIFIED"
    NEEDS_CHANGES = "NEEDS_CHANGES"


class Review(Base):
    """
    Administrator review of a submitted activity assignment.
    
    Each review record represents one review cycle. Multiple review records
    may exist for the same assignment, preserving the complete review history.
    """
    __tablename__ = "activity_reviews"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign keys
    assignment_id = Column(UUID(as_uuid=True), ForeignKey("activity_assignments.id", ondelete="CASCADE"), nullable=False)
    reviewer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Review data
    decision = Column(
        SQLEnum(ReviewDecision, name="review_decision"),
        nullable=False
    )
    remarks = Column(Text, nullable=True)
    
    # Timestamps
    reviewed_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    
    # Relationships
    assignment = relationship("ActivityAssignment", foreign_keys=[assignment_id], overlaps="reviews")
    reviewer = relationship("User", foreign_keys=[reviewer_id])
    
    # Constraints
    __table_args__ = (
        CheckConstraint(
            "decision <> 'NEEDS_CHANGES' OR remarks IS NOT NULL",
            name="ck_activity_reviews_remarks_required"
        ),
    )
