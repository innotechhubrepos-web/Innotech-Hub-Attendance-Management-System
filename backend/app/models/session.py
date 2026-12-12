import uuid
import enum
from sqlalchemy import Column, String, Integer, Enum as SQLEnum, ForeignKey, Text, Date
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.types import DateTime
from sqlalchemy.orm import relationship

from app.core.database import Base


class SessionStatus(str, enum.Enum):
    """Session status enum."""
    SCHEDULED = "scheduled"
    OPEN = "open"
    CLOSED = "closed"


class BoundaryType(str, enum.Enum):
    """Boundary type enum - NO RADIUS."""
    GEOJSON = "GEOJSON"
    CAPTURED_POINTS = "CAPTURED_POINTS"


class Session(Base):
    """Session model for attendance events - boundary-based only."""
    
    __tablename__ = "sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    purpose = Column(Text, nullable=True)
    date = Column(Date, nullable=False)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=False)
    grace_period_minutes = Column(Integer, nullable=False, default=10)
    
    # Boundary configuration (NO RADIUS - Phase 2)
    boundary_type = Column(SQLEnum(BoundaryType, name="boundary_type"), nullable=False)
    geojson = Column(JSONB, nullable=False)  # Always store as GeoJSON polygon
    captured_points = Column(JSONB, nullable=True)  # Original captured points if CAPTURED_POINTS type
    
    # Phase 2 presence monitoring configuration
    gps_update_interval = Column(Integer, nullable=False, default=15)  # seconds
    outside_grace_period = Column(Integer, nullable=False, default=15)  # seconds  
    auto_timeout_minutes = Column(Integer, nullable=False, default=30)  # minutes
    
    status = Column(SQLEnum(SessionStatus, name="session_status"), nullable=False, default=SessionStatus.SCHEDULED)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Block decrement processing
    blocks_processed_at = Column(DateTime(timezone=True), nullable=True, comment="Timestamp when block decrements were processed for session closure")
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    creator = relationship("User", back_populates="sessions", foreign_keys=[created_by])
    attendance_records = relationship("AttendanceRecord", back_populates="session", cascade="all, delete-orphan")
    activities = relationship("Activity", back_populates="session")
    
    def __repr__(self):
        return f"<Session(id={self.id}, title={self.title}, status={self.status})>"
