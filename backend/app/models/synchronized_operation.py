"""Synchronized Operation model for cross-request idempotency tracking."""
from sqlalchemy import Column, String, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.types import DateTime
import uuid

from app.core.database import Base


class SynchronizedOperation(Base):
    """
    Tracks successfully synchronized operations for cross-request idempotency.
    
    Prevents duplicate execution of operations that have already been successfully
    synchronized in a previous request. Uses the client-generated operation_id as
    the idempotency key.
    
    Per Phase 4 requirements:
    - Each operation has a unique client-generated operation ID (FR-72)
    - Retries reuse the same operation ID
    - Synchronization must be idempotent
    """
    __tablename__ = "synchronized_operations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    member_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    operation_id = Column(UUID(as_uuid=True), nullable=False, unique=True, index=True)
    operation_type = Column(String(50), nullable=False)
    synchronized_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Composite index for efficient member-scoped lookups
    __table_args__ = (
        Index('ix_synchronized_operations_member_operation', 'member_id', 'operation_id'),
    )

    def __repr__(self):
        return f"<SynchronizedOperation {self.operation_id}: {self.operation_type} for member {self.member_id}>"
