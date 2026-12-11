import pytest
from app.core.config import settings


def test_environment_variable_defaults():
    """Verify all new environment variables have correct defaults."""
    assert settings.ENVIRONMENT == "development"
    assert settings.LOG_LEVEL == "INFO"
    assert settings.MEDIA_ROOT == "./media"
    assert settings.FRONTEND_URL == "http://localhost:5173"
    assert settings.ACTIVITY_MEDIA_ROOT == "./media/activities"
    assert settings.MAX_ACTIVITY_PHOTOS == 10
    assert settings.MAX_ACTIVITY_VIDEOS == 2
    assert settings.MAX_VIDEO_DURATION_SECONDS == 60
    assert settings.MAX_PHOTO_SIZE_MB == 5
    assert settings.MAX_VIDEO_SIZE_MB == 100
    assert settings.MAX_SYNC_BATCH_SIZE == 500
    assert settings.SYNC_TIMEOUT_SECONDS == 120
    assert settings.AUDIT_RETENTION_DAYS == 365


def test_cors_origins_parsing():
    """Verify CORS_ORIGINS are parsed correctly."""
    assert isinstance(settings.CORS_ORIGINS, list)
    assert len(settings.CORS_ORIGINS) >= 1
    assert "http://localhost:3000" in settings.CORS_ORIGINS or "http://localhost:5173" in settings.CORS_ORIGINS


def test_existing_config_still_works():
    """Verify existing configuration variables still work."""
    assert settings.DATABASE_URL
    assert settings.JWT_SECRET_KEY
    assert settings.JWT_ALGORITHM == "HS256"
    assert settings.JWT_EXPIRATION_MINUTES == 60
    assert settings.ACCOUNT_LOCK_DURATION_MINUTES == 30


def test_spoofing_detection_thresholds():
    """Verify spoofing detection configuration."""
    assert settings.SPOOFING_MOCK_LOCATION_ACCURACY_THRESHOLD == 5.0
    assert settings.SPOOFING_IMPOSSIBLE_TRAVEL_SPEED_THRESHOLD == 500.0
    assert settings.SPOOFING_IMPOSSIBLE_TRAVEL_TIME_WINDOW == 300


def test_backup_configuration():
    """Verify backup configuration."""
    assert settings.BACKUP_DIRECTORY == "./backups"
    assert settings.BACKUP_RETENTION_DAYS == 30
    assert settings.BACKUP_AUTO_VERIFY == True
