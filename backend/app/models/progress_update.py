"""Activity progress update model."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ProgressUpdate(Base):
    """Progress update for an activity assignment."""
    
    __tablename__ = "activity_progress_updates"
    
    # Primary key
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    
    # Foreign keys
    assignment_id: Mapped[UUID] = mapped_column(ForeignKey("activity_assignments.id", ondelete="CASCADE"), nullable=False)
    
    # Fields
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    
    # Relationships
    assignment: Mapped["ActivityAssignment"] = relationship("ActivityAssignment", back_populates="progress_updates")
    evidence_items: Mapped[list["Evidence"]] = relationship("Evidence", back_populates="progress_update", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<ProgressUpdate(id={self.id}, assignment_id={self.assignment_id}, title='{self.title}')>"
