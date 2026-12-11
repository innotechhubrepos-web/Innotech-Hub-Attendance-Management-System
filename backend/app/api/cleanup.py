"""
Admin endpoints for maintenance and cleanup operations.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.core.security import require_admin
from app.services.photo_cleanup_service import (
    cleanup_orphan_photos,
    get_orphan_photos_count,
    get_orphan_photos_details,
    DEFAULT_ORPHAN_AGE_HOURS
)

router = APIRouter(prefix="/admin/cleanup", tags=["Admin - Cleanup"])


class CleanupStatsResponse(BaseModel):
    """Response for cleanup operations."""
    total_scanned: int = Field(..., description="Number of records scanned")
    orphans_identified: int = Field(..., description="Number of orphan records found")
    files_deleted: int = Field(..., description="Number of files successfully deleted")
    records_deleted: int = Field(..., description="Number of database records deleted")
    files_not_found: int = Field(..., description="Number of files already missing")
    errors: list = Field(..., description="List of errors encountered")


class OrphanCountResponse(BaseModel):
    """Response for orphan count query."""
    orphan_count: int = Field(..., description="Number of orphaned photos")
    orphan_age_hours: int = Field(..., description="Age threshold used")


@router.post("/orphan-photos", response_model=CleanupStatsResponse, dependencies=[Depends(require_admin)])
async def cleanup_orphan_photos_endpoint(
    orphan_age_hours: int = DEFAULT_ORPHAN_AGE_HOURS,
    db: AsyncSession = Depends(get_db)
):
    """
    Clean up orphaned attendance photos (Admin only).
    
    Removes attendance photos that were uploaded but never associated with
    a successful check-in and are older than the specified threshold.
    
    **Default threshold:** 24 hours
    
    **Safety:** This operation is idempotent and safe to run repeatedly.
    """
    if orphan_age_hours < 1:
        raise HTTPException(400, detail={"code": "INVALID_AGE_HOURS", "message": "orphan_age_hours must be at least 1"})
    
    if orphan_age_hours > 168:  # 1 week
        raise HTTPException(400, detail={"code": "INVALID_AGE_HOURS", "message": "orphan_age_hours cannot exceed 168 (1 week)"})
    
    stats = await cleanup_orphan_photos(db, orphan_age_hours)
    return stats


@router.get("/orphan-photos/count", response_model=OrphanCountResponse, dependencies=[Depends(require_admin)])
async def get_orphan_photos_count_endpoint(
    orphan_age_hours: int = DEFAULT_ORPHAN_AGE_HOURS,
    db: AsyncSession = Depends(get_db)
):
    """
    Get count of orphaned photos without deleting them (Admin only).
    
    Useful for monitoring before running cleanup.
    """
    count = await get_orphan_photos_count(db, orphan_age_hours)
    return {"orphan_count": count, "orphan_age_hours": orphan_age_hours}


@router.get("/orphan-photos/details", dependencies=[Depends(require_admin)])
async def get_orphan_photos_details_endpoint(
    orphan_age_hours: int = DEFAULT_ORPHAN_AGE_HOURS,
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed list of orphaned photos (Admin only).
    
    Returns detailed information about each orphaned photo for inspection.
    """
    details = await get_orphan_photos_details(db, orphan_age_hours)
    return {"orphans": details, "count": len(details), "orphan_age_hours": orphan_age_hours}
