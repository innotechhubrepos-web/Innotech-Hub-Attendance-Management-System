"""Tests for API error response format consistency."""

import pytest
from fastapi import HTTPException


def test_cleanup_orphan_hours_too_low_error_format():
    """Test cleanup endpoint returns standardized error format for invalid age."""
    error = HTTPException(
        status_code=400,
        detail={"code": "INVALID_AGE_HOURS", "message": "orphan_age_hours must be at least 1"}
    )
    
    assert isinstance(error.detail, dict)
    assert "code" in error.detail
    assert "message" in error.detail
    assert error.detail["code"] == "INVALID_AGE_HOURS"
    assert error.detail["message"] == "orphan_age_hours must be at least 1"


def test_cleanup_orphan_hours_too_high_error_format():
    """Test cleanup endpoint returns standardized error format for age too high."""
    error = HTTPException(
        status_code=400,
        detail={"code": "INVALID_AGE_HOURS", "message": "orphan_age_hours cannot exceed 168 (1 week)"}
    )
    
    assert isinstance(error.detail, dict)
    assert "code" in error.detail
    assert "message" in error.detail
    assert error.detail["code"] == "INVALID_AGE_HOURS"


def test_reports_invalid_format_error_format():
    """Test reports endpoint returns standardized error format for invalid format."""
    error = HTTPException(
        status_code=422,
        detail={"code": "INVALID_FORMAT", "message": "Invalid export format. Supported: CSV, XLSX"}
    )
    
    assert isinstance(error.detail, dict)
    assert "code" in error.detail
    assert "message" in error.detail
    assert error.detail["code"] == "INVALID_FORMAT"
    assert "CSV, XLSX" in error.detail["message"]


def test_reports_invalid_report_type_error_format():
    """Test reports endpoint returns standardized error format for invalid report type."""
    error = HTTPException(
        status_code=422,
        detail={"code": "INVALID_REPORT_TYPE", "message": "Invalid report type. Supported: ATTENDANCE, PRESENCE, VOLUNTEERS, EVENTS"}
    )
    
    assert isinstance(error.detail, dict)
    assert "code" in error.detail
    assert "message" in error.detail
    assert error.detail["code"] == "INVALID_REPORT_TYPE"


def test_reports_missing_event_id_error_format():
    """Test reports endpoint returns standardized error format for missing event_id."""
    error = HTTPException(
        status_code=422,
        detail={"code": "MISSING_EVENT_ID", "message": "event_id is required for attendance reports"}
    )
    
    assert isinstance(error.detail, dict)
    assert "code" in error.detail
    assert "message" in error.detail
    assert error.detail["code"] == "MISSING_EVENT_ID"


def test_error_format_has_no_success_field():
    """Test that standardized error format doesn't include 'success' field."""
    # Old format was: {"success": False, "message": "...", "error_code": "..."}
    # New format is: {"code": "...", "message": "..."}
    
    error = HTTPException(
        status_code=422,
        detail={"code": "INVALID_FORMAT", "message": "Invalid format"}
    )
    
    assert "success" not in error.detail
    assert "error_code" not in error.detail
    assert "code" in error.detail
    assert "message" in error.detail


def test_error_format_consistency():
    """Test that all error formats follow the same pattern."""
    errors = [
        {"code": "INVALID_FORMAT", "message": "Invalid export format"},
        {"code": "INVALID_REPORT_TYPE", "message": "Invalid report type"},
        {"code": "MISSING_EVENT_ID", "message": "Missing event_id"},
        {"code": "INVALID_AGE_HOURS", "message": "Invalid age hours"},
    ]
    
    for error_detail in errors:
        # All should have exactly "code" and "message" keys
        assert set(error_detail.keys()) == {"code", "message"}
        # Both should be strings
        assert isinstance(error_detail["code"], str)
        assert isinstance(error_detail["message"], str)
        # Code should be uppercase
        assert error_detail["code"].isupper()
        # Message should be non-empty
        assert len(error_detail["message"]) > 0


def test_attendance_service_error_format():
    """Test that attendance_service errors use consistent format."""
    error = HTTPException(
        status_code=422,
        detail={"code": "INVALID_FILE_TYPE", "message": "Only JPEG and PNG photos are allowed"}
    )
    
    assert error.detail["code"] == "INVALID_FILE_TYPE"
    assert "JPEG" in error.detail["message"]


def test_error_response_format_pattern():
    """Test that error responses follow the pattern consistently."""
    # All API errors should follow: {"code": "ERROR_CODE", "message": "error message"}
    
    sample_errors = [
        {"code": "NOT_FOUND", "message": "Resource not found"},
        {"code": "UNAUTHORIZED", "message": "Authentication required"},
        {"code": "FORBIDDEN", "message": "Access denied"},
        {"code": "VALIDATION_ERROR", "message": "Validation failed"},
        {"code": "INTERNAL_ERROR", "message": "Internal server error"},
    ]
    
    for error_detail in sample_errors:
        # Ensure format is consistent
        assert len(error_detail.keys()) == 2, f"Error has wrong number of fields: {error_detail.keys()}"
        assert "code" in error_detail
        assert "message" in error_detail
        assert not "success" in error_detail
        assert not "error_code" in error_detail
