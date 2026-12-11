"""
M24 Production Configuration Tests

Verifies Phase 4 environment variables and configuration.
"""

import pytest
from app.core.config import settings


def test_phase4_authentication_security_config():
    """Verify M24 authentication security configuration."""
    assert hasattr(settings, 'MAX_FAILED_LOGIN_ATTEMPTS')
    assert settings.MAX_FAILED_LOGIN_ATTEMPTS == 5
    
    assert hasattr(settings, 'ACCOUNT_LOCK_DURATION_MINUTES')
    assert settings.ACCOUNT_LOCK_DURATION_MINUTES == 30
    
    assert hasattr(settings, 'LOGIN_ATTEMPT_WINDOW_MINUTES')
    assert settings.LOGIN_ATTEMPT_WINDOW_MINUTES == 15


def test_phase4_spoofing_detection_config():
    """Verify M22 spoofing detection thresholds (Phase 4)."""
    assert hasattr(settings, 'SPOOFING_MOCK_LOCATION_ACCURACY_THRESHOLD')
    assert settings.SPOOFING_MOCK_LOCATION_ACCURACY_THRESHOLD == 5.0
    
    assert hasattr(settings, 'SPOOFING_IMPOSSIBLE_TRAVEL_SPEED_THRESHOLD')
    assert settings.SPOOFING_IMPOSSIBLE_TRAVEL_SPEED_THRESHOLD == 500.0
    
    assert hasattr(settings, 'SPOOFING_IMPOSSIBLE_TRAVEL_TIME_WINDOW')
    assert settings.SPOOFING_IMPOSSIBLE_TRAVEL_TIME_WINDOW == 300
    
    assert hasattr(settings, 'SPOOFING_DEVICE_TIME_DRIFT_THRESHOLD')
    assert settings.SPOOFING_DEVICE_TIME_DRIFT_THRESHOLD == 300
    
    assert hasattr(settings, 'SPOOFING_REPEATED_BEHAVIOR_THRESHOLD')
    assert settings.SPOOFING_REPEATED_BEHAVIOR_THRESHOLD == 3
    
    assert hasattr(settings, 'SPOOFING_REPEATED_BEHAVIOR_WINDOW_HOURS')
    assert settings.SPOOFING_REPEATED_BEHAVIOR_WINDOW_HOURS == 24


def test_phase4_backup_config():
    """Verify M23 backup configuration (Phase 4)."""
    assert hasattr(settings, 'BACKUP_DIRECTORY')
    assert settings.BACKUP_DIRECTORY == "./backups"
    
    assert hasattr(settings, 'BACKUP_RETENTION_DAYS')
    assert settings.BACKUP_RETENTION_DAYS == 30
    
    assert hasattr(settings, 'BACKUP_AUTO_VERIFY')
    assert settings.BACKUP_AUTO_VERIFY == True


def test_phase4_background_processing_config():
    """Verify M24 background processing configuration."""
    assert hasattr(settings, 'BACKUP_SCHEDULE_CRON')
    assert settings.BACKUP_SCHEDULE_CRON == "0 2 * * *"


def test_jwt_configuration():
    """Verify JWT configuration for production."""
    assert hasattr(settings, 'JWT_SECRET_KEY')
    assert hasattr(settings, 'JWT_ALGORITHM')
    assert settings.JWT_ALGORITHM == "HS256"
    
    assert hasattr(settings, 'JWT_EXPIRATION_MINUTES')
    assert settings.JWT_EXPIRATION_MINUTES == 60


def test_database_configuration():
    """Verify database configuration exists."""
    assert hasattr(settings, 'DATABASE_URL')
    assert isinstance(settings.DATABASE_URL, str)


def test_cors_configuration():
    """Verify CORS configuration."""
    assert hasattr(settings, 'CORS_ORIGINS')
    assert isinstance(settings.CORS_ORIGINS, list)


# Summary: 7 configuration verification tests covering all Phase 4 settings
