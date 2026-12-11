"""Tests for attendance photo upload validation."""

import pytest
from io import BytesIO
from unittest.mock import MagicMock, AsyncMock
from fastapi import HTTPException

from app.services import attendance_service


@pytest.mark.asyncio
async def test_validate_photo_accepts_jpeg():
    """Test that JPEG photos are accepted."""
    # Create a mock UploadFile with JPEG content type
    file = MagicMock()
    file.content_type = "image/jpeg"
    file.read = AsyncMock(return_value=b'\xff\xd8\xff\xe0\x00\x10JFIF')
    file.seek = AsyncMock()
    
    # Should not raise
    await attendance_service.validate_photo(file)


@pytest.mark.asyncio
async def test_validate_photo_accepts_png():
    """Test that PNG photos are accepted."""
    # Create a mock UploadFile with PNG content type
    file = MagicMock()
    file.content_type = "image/png"
    file.read = AsyncMock(return_value=b'\x89PNG\r\n\x1a\n')
    file.seek = AsyncMock()
    
    # Should not raise
    await attendance_service.validate_photo(file)


@pytest.mark.asyncio
async def test_validate_photo_rejects_gif():
    """Test that GIF photos are rejected."""
    # Create a mock UploadFile with GIF content type
    file = MagicMock()
    file.content_type = "image/gif"
    file.read = AsyncMock(return_value=b'GIF89a')
    file.seek = AsyncMock()
    
    with pytest.raises(HTTPException) as exc_info:
        await attendance_service.validate_photo(file)
    
    assert exc_info.value.status_code == 422
    assert exc_info.value.detail["code"] == "INVALID_FILE_TYPE"


@pytest.mark.asyncio
async def test_validate_photo_rejects_svg():
    """Test that SVG photos are rejected."""
    file = MagicMock()
    file.content_type = "image/svg+xml"
    file.read = AsyncMock(return_value=b'<svg>')
    file.seek = AsyncMock()
    
    with pytest.raises(HTTPException) as exc_info:
        await attendance_service.validate_photo(file)
    
    assert exc_info.value.status_code == 422
    assert exc_info.value.detail["code"] == "INVALID_FILE_TYPE"


@pytest.mark.asyncio
async def test_validate_photo_rejects_oversized():
    """Test that photos over 5MB are rejected."""
    file = MagicMock()
    file.content_type = "image/png"
    # Return data larger than 5MB
    file.read = AsyncMock(return_value=b'\x89PNG' + (b'\x00' * (6 * 1024 * 1024)))
    file.seek = AsyncMock()
    
    with pytest.raises(HTTPException) as exc_info:
        await attendance_service.validate_photo(file)
    
    assert exc_info.value.status_code == 413
    assert exc_info.value.detail["code"] == "FILE_TOO_LARGE"


@pytest.mark.asyncio
async def test_validate_photo_accepts_5mb_exact():
    """Test that exactly 5MB photos are accepted."""
    file = MagicMock()
    file.content_type = "image/png"
    # Return exactly 5MB of data
    file.read = AsyncMock(return_value=b'\x89PNG' + (b'\x00' * (5 * 1024 * 1024 - 4)))
    file.seek = AsyncMock()
    
    # Should not raise
    await attendance_service.validate_photo(file)


@pytest.mark.asyncio
async def test_validate_photo_rejects_invalid_mime_type():
    """Test that invalid MIME types are rejected."""
    file = MagicMock()
    file.content_type = "application/pdf"  # Wrong MIME type
    file.read = AsyncMock(return_value=b'%PDF')
    file.seek = AsyncMock()
    
    with pytest.raises(HTTPException) as exc_info:
        await attendance_service.validate_photo(file)
    
    assert exc_info.value.status_code == 422
    assert exc_info.value.detail["code"] == "INVALID_FILE_TYPE"
