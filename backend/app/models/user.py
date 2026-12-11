import uuid
import enum
from datetime import datetime, timezone
from sqlalchemy import Column, String, Enum as SQLEnum, Integer, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.types import DateTime
from sqlalchemy.orm import relationship

from app.core.database import Base


class UserRole(str, enum.Enum):
    """User role enum."""
    ADMIN = "admin"
    MEMBER = "member"


class User(Base):
    """User model for authentication and authorization."""
    
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole, name="user_role"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # M24 Authentication Security fields
    failed_login_attempts = Column(Integer, nullable=False, server_default='0')
    account_locked_until = Column(DateTime(timezone=True), nullable=True, index=True)
    jwt_revoked_at = Column(DateTime(timezone=True), nullable=True, index=True)
    
    # Relationships
    sessions = relationship("Session", back_populates="creator", foreign_keys="Session.created_by")
    attendance_records = relationship("AttendanceRecord", back_populates="member", foreign_keys="AttendanceRecord.member_id")
    emergency_tickets = relationship("EmergencyTicket", back_populates="volunteer", foreign_keys="EmergencyTicket.user_id")
    volunteer_blocks = relationship("VolunteerBlock", back_populates="volunteer", foreign_keys="VolunteerBlock.volunteer_id")
    
    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"
