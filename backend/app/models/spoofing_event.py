"""Spoofing Event model for security and suspicious activity tracking."""
from sqlalchemy import Column, String, Text, Numeric, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.types import DateTime
import uuid

from app.core.database import Base


class SpoofingEvent(Base):
    """
    Spoofing Event records for security monitoring and suspicious activity detection.
    
    Per documentation: Security events retain sufficient information for authorized
    administrators to investigate detected conditions (FR-94).
    
    Suspicious detection results are recorded as security events (FR-93).
    """
    __tablename__ = "spoofing_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    attendance_id = Column(UUID(as_uuid=True), ForeignKey("attendance_records.id"), nullable=True)
    event_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    detection_type = Column(String(100), nullable=False, index=True)
    confidence = Column(Numeric(5, 4), nullable=True)
    description = Column(Text, nullable=False)
    
    device_information = Column(JSONB, nullable=True)
    location_snapshot = Column(JSONB, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    def __repr__(self):
        return f"<SpoofingEvent {self.id}: {self.user_id} - {self.detection_type}>"
