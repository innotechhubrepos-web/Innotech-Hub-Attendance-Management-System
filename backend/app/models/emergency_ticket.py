from sqlalchemy import Column, String, Text, ForeignKey, DateTime, Enum as SQLEnum, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from app.core.database import Base


class TicketStatus(str, enum.Enum):
    """Emergency ticket status per API Contract."""
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
    RESOLVED = "RESOLVED"


class EmergencyTicket(Base):
    """
    Emergency ticket for requesting early departure from an event.
    
    Per API Contract:
    - One active ticket per attendance record
    - Only PENDING tickets can be cancelled
    - APPROVED tickets become RESOLVED when volunteer exits
    - All actions logged to activity history
    """
    __tablename__ = "emergency_tickets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    attendance_id = Column(UUID(as_uuid=True), ForeignKey("attendance_records.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    event_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False)
    
    reason = Column(String(255), nullable=False)
    description = Column(String(100), nullable=False)  # Max 100 chars per contract
    status = Column(String(20), nullable=False, server_default="PENDING")
    
    admin_notes = Column(Text, nullable=True)
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    attendance = relationship("AttendanceRecord", back_populates="emergency_tickets")
    volunteer = relationship("User", foreign_keys=[user_id], back_populates="emergency_tickets")
    reviewer = relationship("User", foreign_keys=[reviewed_by])
    event = relationship("Session")

    __table_args__ = (
        Index("idx_emergency_tickets_attendance", "attendance_id"),
        Index("idx_emergency_tickets_user", "user_id"),
        Index("idx_emergency_tickets_event", "event_id"),
        Index("idx_emergency_tickets_status", "status"),
        # Unique constraint: one PENDING ticket per attendance
        Index(
            "idx_one_pending_per_attendance",
            "attendance_id",
            unique=True,
            postgresql_where=(status == "PENDING")
        ),
    )
    
    def __repr__(self):
        return f"<EmergencyTicket(id={self.id}, user_id={self.user_id}, status={self.status})>"
