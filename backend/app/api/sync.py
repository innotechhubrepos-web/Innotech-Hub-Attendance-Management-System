"""Synchronization API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, require_member
from app.models.user import User
from app.schemas.synchronization import (
    SyncRequest,
    SyncResponse,
    SyncStatusResponse
)
from app.services.synchronization_service import SynchronizationService


router = APIRouter(prefix="/sync", tags=["synchronization"])


@router.post("", response_model=SyncResponse, status_code=status.HTTP_200_OK)
async def synchronize_offline_data(
    request: SyncRequest,
    current_user: User = Depends(require_member),
    db: AsyncSession = Depends(get_db)
):
    """
    Synchronize offline operations.
    
    Processes all pending offline operations in a single request.
    Operations are processed in chronological order.
    
    - **device_id**: Unique device identifier
    - **last_sync_at**: Optional timestamp of previous sync
    - **operations**: Queue of pending operations to sync
    
    Returns synchronization results with success/failure status for each operation.
    """
    service = SynchronizationService(db)
    
    result = await service.process_sync(
        device_id=str(request.device_id),
        last_sync_at=request.last_sync_at,
        operations=[
            {
                "operationId": str(op.operation_id),
                "operationType": op.operation_type,
                "createdAt": op.created_at,
                "payload": op.payload
            }
            for op in request.operations
        ],
        member_id=current_user.id
    )
    
    return result


@router.get("/status", response_model=SyncStatusResponse, status_code=status.HTTP_200_OK)
async def get_synchronization_status(
    current_user: User = Depends(require_member),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current synchronization status.
    
    Returns the current state of synchronization for the authenticated member.
    
    Note: This is a placeholder implementation. In a production system, 
    the backend would track synchronization state per device/member.
    For Phase 4 Milestone 1, we provide a minimal status response.
    """
    # Minimal implementation - frontend manages queue state
    # Backend returns basic connectivity status
    return {
        "status": "ONLINE",
        "syncState": "IDLE",
        "lastSuccessfulSyncAt": None,
        "pendingOperations": 0,
        "failedOperations": 0,
        "isSynchronizationInProgress": False,
        "lastSynchronization": None
    }
