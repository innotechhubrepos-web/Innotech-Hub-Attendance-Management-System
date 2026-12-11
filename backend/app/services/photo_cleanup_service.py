"""
Orphan photo cleanup service for attendance photo uploads.

This service identifies and removes orphaned attendance photos that were uploaded
but never associated with a successful check-in.
"""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.attendance_photo_upload import AttendancePhotoUpload


# Default cleanup threshold: photos older than 24 hours without association
DEFAULT_ORPHAN_AGE_HOURS = 24


async def cleanup_orphan_photos(
    db: AsyncSession,
    orphan_age_hours: int = DEFAULT_ORPHAN_AGE_HOURS
) -> dict:
    """
    Clean up orphaned attendance photos.
    
    Identifies and removes attendance photos that:
    - Have no associated check-in (associated_checkin_id IS NULL)
    - Are older than the specified age threshold
    
    Args:
        db: Database session
        orphan_age_hours: Age threshold in hours (default: 24)
        
    Returns:
        Dictionary with cleanup statistics:
        - total_scanned: Number of records scanned
        - orphans_identified: Number of orphan records found
        - files_deleted: Number of files successfully deleted
        - records_deleted: Number of database records deleted
        - files_not_found: Number of files already missing
        - errors: List of error details if any
    """
    cutoff_time = datetime.now(timezone.utc) - timedelta(hours=orphan_age_hours)
    
    stats = {
        "total_scanned": 0,
        "orphans_identified": 0,
        "files_deleted": 0,
        "records_deleted": 0,
        "files_not_found": 0,
        "errors": []
    }
    
    try:
        # Find orphaned photos
        result = await db.execute(
            select(AttendancePhotoUpload).where(
                and_(
                    AttendancePhotoUpload.associated_checkin_id.is_(None),
                    AttendancePhotoUpload.uploaded_at < cutoff_time
                )
            )
        )
        
        orphans = result.scalars().all()
        stats["total_scanned"] = len(orphans)
        stats["orphans_identified"] = len(orphans)
        
        # Process each orphan
        for upload in orphans:
            try:
                # Attempt to delete file
                file_path = Path(upload.photo_reference)
                if file_path.exists():
                    file_path.unlink()
                    stats["files_deleted"] += 1
                else:
                    stats["files_not_found"] += 1
                
                # Delete database record
                await db.delete(upload)
                stats["records_deleted"] += 1
                
            except Exception as e:
                error_detail = {
                    "upload_id": str(upload.id),
                    "photo_reference": upload.photo_reference,
                    "error": str(e)
                }
                stats["errors"].append(error_detail)
        
        # Commit all deletions
        await db.commit()
        
    except Exception as e:
        await db.rollback()
        stats["errors"].append({"general_error": str(e)})
    
    return stats


async def get_orphan_photos_count(
    db: AsyncSession,
    orphan_age_hours: int = DEFAULT_ORPHAN_AGE_HOURS
) -> int:
    """
    Get count of orphaned photos without deleting them.
    
    Useful for monitoring and alerting.
    
    Args:
        db: Database session
        orphan_age_hours: Age threshold in hours
        
    Returns:
        Count of orphaned photos
    """
    cutoff_time = datetime.now(timezone.utc) - timedelta(hours=orphan_age_hours)
    
    result = await db.execute(
        select(AttendancePhotoUpload).where(
            and_(
                AttendancePhotoUpload.associated_checkin_id.is_(None),
                AttendancePhotoUpload.uploaded_at < cutoff_time
            )
        )
    )
    
    orphans = result.scalars().all()
    return len(orphans)


async def get_orphan_photos_details(
    db: AsyncSession,
    orphan_age_hours: int = DEFAULT_ORPHAN_AGE_HOURS
) -> List[dict]:
    """
    Get detailed list of orphaned photos without deleting them.
    
    Useful for inspection and debugging.
    
    Args:
        db: Database session
        orphan_age_hours: Age threshold in hours
        
    Returns:
        List of dictionaries with orphan details
    """
    cutoff_time = datetime.now(timezone.utc) - timedelta(hours=orphan_age_hours)
    
    result = await db.execute(
        select(AttendancePhotoUpload).where(
            and_(
                AttendancePhotoUpload.associated_checkin_id.is_(None),
                AttendancePhotoUpload.uploaded_at < cutoff_time
            )
        )
    )
    
    orphans = result.scalars().all()
    
    details = []
    for upload in orphans:
        file_exists = Path(upload.photo_reference).exists()
        details.append({
            "upload_id": str(upload.id),
            "member_id": str(upload.member_id),
            "device_id": str(upload.device_id),
            "photo_reference": upload.photo_reference,
            "uploaded_at": upload.uploaded_at.isoformat(),
            "age_hours": (datetime.now(timezone.utc) - upload.uploaded_at).total_seconds() / 3600,
            "file_exists": file_exists
        })
    
    return details
