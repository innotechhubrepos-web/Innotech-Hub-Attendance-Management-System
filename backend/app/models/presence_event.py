import uuid
import enum
from sqlalchemy import Column, String, Float, Boolean, Enum as SQLEnum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.types import DateTime
from sqlalchemy.orm import relationship

from app.core.database import Base


class PresenceEventType(str, enum.Enum):
    """Presence event type enum."""
    CHECK_IN = "CHECK_IN"
    LOCATION_UPDATE = "LOCATION_UPDATE"
    LEFT = "LEFT"
    RETURNED = "RETURNED"
    CHECK_OUT = "CHECK_OUT"
    DISCONNECTED = "DISCONNECTED"


class PresenceStatus(str, enum.Enum):
    """Presence status enum."""
    ACTIVE = "ACTIVE"
    OUTSIDE = "OUTSIDE"
    LEFT = "LEFT"
    RETURNED = "RETURNED"
    DISCONNECTED = "DISCONNECTED"
    COMPLETED = "COMPLETED"


class PresenceEvent(Base):
    """Presence event tracking member location during an active session."""
    
    __tablename__ = "presence_events"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    attendance_id = Column(UUID(as_uuid=True), ForeignKey("attendance_records.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Event details
    event_type = Column(SQLEnum(PresenceEventType, name="presence_event_type"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    accuracy = Column(Float, nullable=True)
    provider = Column(String(20), nullable=True)  # "gps" or "network"
    
    # Timestamps
    captured_at = Column(DateTime(timezone=True), nullable=True)  # Client device time
    recorded_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)  # Server time (use for logic)
    
    # Boundary detection result
    inside_boundary = Column(Boolean, nullable=False)
    status = Column(SQLEnum(PresenceStatus, name="presence_status"), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    attendance_record = relationship("AttendanceRecord", back_populates="presence_events")
    
    def __repr__(self):
        return f"<PresenceEvent(id={self.id}, type={self.event_type}, inside={self.inside_boundary}, status={self.status})>"
