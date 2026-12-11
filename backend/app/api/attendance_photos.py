"""Attendance photo upload API for offline synchronization."""

from uuid import UUID
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import require_member
from app.schemas.attendance_photo import AttendancePhotoUploadResponse
from app.services import attendance_service

router = APIRouter()


@router.post("/photos", response_model=AttendancePhotoUploadResponse, status_code=201)
async def upload_attendance_photo(
    photo: UploadFile = File(..., description="Attendance photo (JPEG/PNG, max 5MB)"),
    device_id: UUID = Form(..., description="Device identifier for tracking"),
    current_user = Depends(require_member),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload an attendance photo for later use in offline check-in synchronization.
    
    This endpoint allows members to pre-upload photos when connectivity is available,
    which can then be referenced during CHECK_IN synchronization operations.
    
    The photo is validated and stored with ownership tracking to prevent unauthorized use.
    
    Validation:
    - JPEG/PNG MIME type only
    - Maximum 5MB file size
    - File integrity checks
    """
    # Validate photo before saving (reuse existing validation from attendance_service)
    await attendance_service.validate_photo(photo)
    
    photo_reference, upload_id = await attendance_service.save_attendance_photo_upload(
        photo_file=photo,
        member_id=current_user.id,
        device_id=device_id,
        db=db
    )
    
    # Create audit log for photo upload
    from app.services.activity_history_service import create_history_record
    from app.models.activity_history import HistoryCategory, ActivityType
    
    await create_history_record(
        db=db,
        user_id=current_user.id,
        category=HistoryCategory.ATTENDANCE,
        activity_type=ActivityType.PHOTO_UPLOADED,
        title="Attendance Photo Uploaded",
        description=f"Uploaded attendance photo for offline check-in (device: {str(device_id)[:8]}...)",
        extra_data={
            "photo_reference": photo_reference,
            "upload_id": str(upload_id),
            "device_id": str(device_id)
        }
    )
    
    from datetime import datetime, timezone
    return AttendancePhotoUploadResponse(
        photo_reference=photo_reference,
        upload_id=upload_id,
        uploaded_at=datetime.now(timezone.utc)
    )
