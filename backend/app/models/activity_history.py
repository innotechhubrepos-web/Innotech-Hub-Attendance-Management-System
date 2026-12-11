"""Activity History model for tracking volunteer actions and events."""
from sqlalchemy import Column, String, DateTime, Text, Enum as SQLEnum, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
import uuid
import enum

from app.core.database import Base


class HistoryCategory(str, enum.Enum):
    """History record categories."""
    ATTENDANCE = "ATTENDANCE"
    PRESENCE = "PRESENCE"
    ACTIVITY = "ACTIVITY"
    EMERGENCY = "EMERGENCY"
    BLOCK = "BLOCK"
    NOTIFICATION = "NOTIFICATION"
    ADMIN = "ADMIN"
    SYSTEM = "SYSTEM"


class ActivityType(str, enum.Enum):
    """Activity types for history records."""
    CHECK_IN = "CHECK_IN"
    CHECK_OUT = "CHECK_OUT"
    PRESENCE_OK = "PRESENCE_OK"
    LEFT = "LEFT"
    RETURNED = "RETURNED"
    ACTIVITY_ASSIGNED = "ACTIVITY_ASSIGNED"
    ACTIVITY_UPDATED = "ACTIVITY_UPDATED"
    ACTIVITY_COMPLETED = "ACTIVITY_COMPLETED"
    EMERGENCY_CREATED = "EMERGENCY_CREATED"
    EMERGENCY_APPROVED = "EMERGENCY_APPROVED"
    EMERGENCY_REJECTED = "EMERGENCY_REJECTED"
    EMERGENCY_CANCELLED = "EMERGENCY_CANCELLED"
    BLOCK_APPLIED = "BLOCK_APPLIED"
    BLOCK_REMOVED = "BLOCK_REMOVED"
    NOTIFICATION_SENT = "NOTIFICATION_SENT"
    PROFILE_UPDATED = "PROFILE_UPDATED"
    SESSION_JOINED = "SESSION_JOINED"
    SESSION_COMPLETED = "SESSION_COMPLETED"
    PHOTO_UPLOADED = "PHOTO_UPLOADED"


class ActivityHistory(Base):
    """
    Activity History records for tracking volunteer actions and events.
    
    Per API Contract: Immutable audit trail of volunteer activity.
    
    M21 Extensions:
    - previous_values: Entity state before change (for audit trail)
    - new_values: Entity state after change (for audit trail)
    - actor_id: User who performed the action (may differ from user_id for admin actions)
    - retention_days: Configurable retention policy (NULL = retain indefinitely)
    """
    __tablename__ = "activity_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    event_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=True, index=True)
    attendance_id = Column(UUID(as_uuid=True), ForeignKey("attendance_records.id"), nullable=True)
    
    category = Column(SQLEnum(HistoryCategory), nullable=False, index=True)
    activity_type = Column(SQLEnum(ActivityType), nullable=False, index=True)
    
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    
    extra_data = Column(JSONB, nullable=True)
    
    # M21 Audit enhancements
    previous_values = Column(JSONB, nullable=True, comment="Entity state before change")
    new_values = Column(JSONB, nullable=True, comment="Entity state after change")
    actor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True, 
                     comment="User who performed the action (for admin actions on behalf of members)")
    retention_days = Column(Integer, nullable=True, index=True,
                           comment="Retention policy in days (NULL = retain indefinitely)")
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    def __repr__(self):
        return f"<ActivityHistory {self.id}: {self.user_id} - {self.activity_type}>"
