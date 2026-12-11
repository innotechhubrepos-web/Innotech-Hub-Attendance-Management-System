from sqlalchemy import Column, String, Float, Integer, Boolean, Enum as SQLEnum, ForeignKey, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.types import DateTime
from sqlalchemy.orm import relationship
import uuid
import enum

from app.core.database import Base


class AttendanceStatus(str, enum.Enum):
    """Attendance status enum."""
    PRESENT = "present"
    LATE = "late"
    PENDING_VERIFICATION = "pending_verification"
    REJECTED = "rejected"


class AttendanceRecord(Base):
    """Attendance record for a member checking into a session."""
    
    __tablename__ = "attendance_records"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    member_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Check-in data
    check_in_time = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    gps_accuracy_meters = Column(Float, nullable=False)
    distance_meters = Column(Float, nullable=False)
    photo_path = Column(String(500), nullable=False)
    
    # Check-out data (Phase 2)
    check_out_time = Column(DateTime(timezone=True), nullable=True)
    attendance_duration_minutes = Column(Integer, nullable=True)
    outside_duration_minutes = Column(Integer, nullable=True)
    checked_out = Column(Boolean, nullable=False, default=False)
    
    # Status
    final_status = Column(
        SQLEnum(AttendanceStatus, name="attendance_status"),
        nullable=False,
        default=AttendanceStatus.PRESENT
    )
    flag_reason = Column(String(100), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    session = relationship("Session", back_populates="attendance_records")
    member = relationship("User", back_populates="attendance_records", foreign_keys=[member_id])
    presence_events = relationship("PresenceEvent", back_populates="attendance_record", cascade="all, delete-orphan")
    emergency_tickets = relationship("EmergencyTicket", back_populates="attendance", cascade="all, delete-orphan")
    
    # Constraints
    __table_args__ = (
        CheckConstraint("gps_accuracy_meters >= 0", name="check_gps_accuracy_positive"),
        UniqueConstraint("session_id", "member_id", name="uq_session_member"),
    )
    
    def __repr__(self):
        return f"<AttendanceRecord(id={self.id}, member_id={self.member_id}, status={self.final_status})>"
