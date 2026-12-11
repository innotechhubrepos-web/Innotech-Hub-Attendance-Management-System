"""Activity Template models."""

from datetime import datetime
from sqlalchemy import Column, String, Integer, Text, DateTime, ForeignKey, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, ENUM
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class ActivityTemplate(Base):
    """
    Reusable activity template for different event types.
    
    Templates reduce repetitive activity creation by allowing administrators
    to generate predefined sets of activities for recurring events.
    """
    __tablename__ = "activity_templates"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Fields
    name = Column(String(255), nullable=False)
    event_type = Column(String(100), nullable=False)
    
    # Foreign keys
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by])
    items = relationship("ActivityTemplateItem", back_populates="template", cascade="all, delete-orphan", order_by="ActivityTemplateItem.display_order")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint("event_type", "name", name="uq_template_name"),
    )


class ActivityTemplateItem(Base):
    """
    Individual activity definition within a template.
    
    When a template is applied, these records are copied into the activities table
    as new draft activities.
    """
    __tablename__ = "activity_template_items"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign keys
    template_id = Column(UUID(as_uuid=True), ForeignKey("activity_templates.id", ondelete="CASCADE"), nullable=False)
    
    # Fields
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(100), nullable=False)
    priority = Column(
        ENUM('LOW', 'MEDIUM', 'HIGH', 'CRITICAL', name='activity_priority', create_type=False),
        nullable=False,
        server_default='MEDIUM'
    )
    display_order = Column(Integer, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    
    # Relationships
    template = relationship("ActivityTemplate", back_populates="items")
    
    # Constraints
    __table_args__ = (
        CheckConstraint("display_order > 0", name="ck_template_item_display_order"),
    )
