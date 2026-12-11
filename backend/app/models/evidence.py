"""Activity evidence model."""

import enum
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import ENUM

from app.core.database import Base


class EvidenceType(str, enum.Enum):
    """Evidence type enum."""
    PHOTO = "PHOTO"
    VIDEO = "VIDEO"


class Evidence(Base):
    """Evidence for an activity progress update."""
    
    __tablename__ = "activity_evidence"
    
    # Primary key
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    
    # Foreign keys
    progress_update_id: Mapped[UUID] = mapped_column(ForeignKey("activity_progress_updates.id", ondelete="CASCADE"), nullable=False)
    
    # Fields
    evidence_type: Mapped[str] = mapped_column(ENUM('PHOTO', 'VIDEO', name='evidence_type', create_type=False), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    captured_latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    captured_longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    device_information: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    
    # Relationships
    progress_update: Mapped["ProgressUpdate"] = relationship("ProgressUpdate", back_populates="evidence_items")
    
    def __repr__(self) -> str:
        return f"<Evidence(id={self.id}, type={self.evidence_type}, file_path='{self.file_path}')>"
