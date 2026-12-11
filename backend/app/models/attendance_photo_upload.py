"""Attendance photo upload tracking model for offline synchronization."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PGUUID

from app.core.database import Base


class AttendancePhotoUpload(Base):
    """Tracks pre-uploaded attendance photos for offline check-in synchronization."""
    
    __tablename__ = "attendance_photo_uploads"
    
    # Primary key
    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Foreign keys
    member_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Fields
    device_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    photo_reference: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    
    # Association with attendance (nullable until check-in syncs)
    associated_checkin_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("attendance_records.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    
    # Relationships
    member: Mapped["User"] = relationship("User", foreign_keys=[member_id])
    attendance: Mapped["AttendanceRecord"] = relationship(
        "AttendanceRecord",
        foreign_keys=[associated_checkin_id],
        lazy="select"
    )
    
    def __repr__(self) -> str:
        return f"<AttendancePhotoUpload(id={self.id}, member_id={self.member_id}, photo_reference='{self.photo_reference}')>"
