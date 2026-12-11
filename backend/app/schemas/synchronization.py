"""Synchronization schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, validator
from uuid import UUID


class SyncOperation(BaseModel):
    """Single offline operation to synchronize."""
    
    operation_id: UUID = Field(..., alias="operationId")
    operation_type: str = Field(..., alias="operationType")
    created_at: datetime = Field(..., alias="createdAt")
    payload: Dict[str, Any]
    
    class Config:
        populate_by_name = True


class SyncRequest(BaseModel):
    """Synchronization request."""
    
    device_id: UUID = Field(..., alias="deviceId")
    last_sync_at: Optional[datetime] = Field(None, alias="lastSyncAt")
    operations: List[SyncOperation]
    
    @validator("operations")
    def validate_operations_not_empty(cls, v):
        """Ensure operations list is not empty."""
        if not v or len(v) == 0:
            raise ValueError("Synchronization queue cannot be empty")
        return v
    
    class Config:
        populate_by_name = True


class SyncOperationResult(BaseModel):
    """Result of processing a single operation."""
    
    operation_id: UUID = Field(..., alias="operationId")
    status: str  # "SUCCESS", "FAILED", "DUPLICATE"
    reason: Optional[str] = None
    error_code: Optional[str] = Field(None, alias="errorCode")
    
    class Config:
        populate_by_name = True


class SyncResponse(BaseModel):
    """Synchronization response."""
    
    processed: int
    successful: int
    failed: int
    last_sync_at: str = Field(..., alias="lastSyncAt")
    results: List[SyncOperationResult]
    
    class Config:
        populate_by_name = True


class SyncStatusLastSync(BaseModel):
    """Last synchronization information."""
    
    started_at: datetime = Field(..., alias="startedAt")
    completed_at: datetime = Field(..., alias="completedAt")
    processed_operations: int = Field(..., alias="processedOperations")
    successful_operations: int = Field(..., alias="successfulOperations")
    failed_operations: int = Field(..., alias="failedOperations")
    
    class Config:
        populate_by_name = True


class SyncStatusResponse(BaseModel):
    """Synchronization status response."""
    
    status: str  # "ONLINE", "OFFLINE"
    sync_state: str = Field(..., alias="syncState")  # "IDLE", "SYNCING"
    last_successful_sync_at: Optional[datetime] = Field(None, alias="lastSuccessfulSyncAt")
    pending_operations: int = Field(..., alias="pendingOperations")
    failed_operations: int = Field(..., alias="failedOperations")
    is_synchronization_in_progress: bool = Field(..., alias="isSynchronizationInProgress")
    last_synchronization: Optional[SyncStatusLastSync] = Field(None, alias="lastSynchronization")
    
    class Config:
        populate_by_name = True
