import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).parent.parent.parent / ".env"),
        case_sensitive=True,
        extra="ignore"  # Ignore extra fields in .env
    )
    
    # Database
    DATABASE_URL: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/attendance_app_dev",
        description="PostgreSQL database URL"
    )
    
    # JWT Authentication
    JWT_SECRET_KEY: str = Field(
        default="CHANGE_THIS_IN_PRODUCTION_USE_SECURE_RANDOM_STRING",
        description="Secret key for JWT tokens"
    )
    JWT_ALGORITHM: str = Field(default="HS256", description="JWT algorithm")
    JWT_EXPIRATION_MINUTES: int = Field(default=60, description="JWT token expiration in minutes")
    
    # M24 Authentication Security (Rate Limiting & Account Locking)
    MAX_FAILED_LOGIN_ATTEMPTS: int = Field(
        default=5,
        description="Maximum failed login attempts before account lock"
    )
    ACCOUNT_LOCK_DURATION_MINUTES: int = Field(
        default=30,
        description="Duration to lock account after max failed attempts"
    )
    LOGIN_ATTEMPT_WINDOW_MINUTES: int = Field(
        default=15,
        description="Time window for tracking failed login attempts"
    )
    
    # Application
    APP_TITLE: str = Field(default="InnoTech Hub Attendance API", description="API title")
    APP_VERSION: str = Field(default="2.0.0", description="API version")
    
    # Environment: development, staging, or production
    ENVIRONMENT: str = Field(
        default="development",
        description="Environment: development, staging, or production"
    )
    
    # DEBUG mode - defaults based on environment
    # Development: default True (can be overridden)
    # Production/Staging: default False (can be explicitly set, but will be validated)
    DEBUG: bool = Field(
        default=True,
        description="Debug mode (dangerous in production - will fail on startup if enabled in production)"
    )
    
    LOG_LEVEL: str = Field(
        default="INFO",
        description="Logging level: DEBUG, INFO, WARNING, ERROR"
    )
    
    # Media
    MEDIA_ROOT: str = Field(
        default="./media",
        description="Directory for storing photo evidence"
    )
    
    # CORS
    CORS_ORIGINS: str = Field(
        default="http://localhost:3000,http://localhost:5173",
        description="Allowed CORS origins (comma-separated)"
    )
    FRONTEND_URL: str = Field(
        default="http://localhost:5173",
        description="Frontend URL for CORS and error responses"
    )
    
    # Phase 3: Activity Management Media
    ACTIVITY_MEDIA_ROOT: str = Field(
        default="./media/activities",
        description="Root directory for activity evidence"
    )
    MAX_ACTIVITY_PHOTOS: int = Field(
        default=10,
        description="Maximum photos per activity submission"
    )
    MAX_ACTIVITY_VIDEOS: int = Field(
        default=2,
        description="Maximum videos per activity submission"
    )
    MAX_VIDEO_DURATION_SECONDS: int = Field(
        default=60,
        description="Maximum video duration in seconds"
    )
    MAX_PHOTO_SIZE_MB: int = Field(
        default=5,
        description="Maximum uploaded photo size in MB"
    )
    MAX_VIDEO_SIZE_MB: int = Field(
        default=100,
        description="Maximum uploaded video size in MB"
    )
    
    # Phase 4: Production Hardening
    MAX_SYNC_BATCH_SIZE: int = Field(
        default=500,
        description="Maximum operations accepted in a single sync request"
    )
    SYNC_TIMEOUT_SECONDS: int = Field(
        default=120,
        description="Maximum sync request processing time in seconds"
    )
    AUDIT_RETENTION_DAYS: int = Field(
        default=365,
        description="Audit log retention policy in days"
    )
    
    # Spoofing Detection Thresholds (M22)
    SPOOFING_MOCK_LOCATION_ACCURACY_THRESHOLD: float = Field(
        default=5.0,
        description="Suspicious accuracy threshold in meters for mock location detection"
    )
    SPOOFING_IMPOSSIBLE_TRAVEL_SPEED_THRESHOLD: float = Field(
        default=500.0,
        description="Maximum physically possible travel speed in km/h"
    )
    SPOOFING_IMPOSSIBLE_TRAVEL_TIME_WINDOW: int = Field(
        default=300,
        description="Time window in seconds for impossible travel detection"
    )
    SPOOFING_DEVICE_TIME_DRIFT_THRESHOLD: int = Field(
        default=300,
        description="Maximum acceptable time drift between client and server in seconds"
    )
    SPOOFING_REPEATED_BEHAVIOR_THRESHOLD: int = Field(
        default=3,
        description="Number of suspicious events within time window to trigger repeated behavior alert"
    )
    SPOOFING_REPEATED_BEHAVIOR_WINDOW_HOURS: int = Field(
        default=24,
        description="Time window in hours for repeated suspicious behavior detection"
    )
    
    # Backup Configuration (M23)
    BACKUP_DIRECTORY: str = Field(
        default="./backups",
        description="Directory for storing backup files"
    )
    BACKUP_RETENTION_DAYS: int = Field(
        default=30,
        description="Number of days to retain backup files"
    )
    BACKUP_AUTO_VERIFY: bool = Field(
        default=True,
        description="Automatically verify backups after creation"
    )
    
    # M24 Background Processing
    BACKUP_SCHEDULE_CRON: str = Field(
        default="0 2 * * *",
        description="Cron expression for scheduled backups (default: 2 AM daily)"
    )
    
    @field_validator("CORS_ORIGINS")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from comma-separated string."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    @field_validator("DEBUG")
    @classmethod
    def validate_debug_for_environment(cls, v, info):
        """Validate that DEBUG is not enabled in production or staging."""
        # Get ENVIRONMENT from the context if available
        env = info.data.get("ENVIRONMENT", os.getenv("ENVIRONMENT", "development"))
        
        # In production/staging, DEBUG must be False
        if env in ("production", "staging"):
            if v is True:
                raise ValueError(
                    f"DEBUG=True is not allowed in {env} environment. "
                    "Set DEBUG=False or remove the DEBUG variable from .env"
                )
        
        return v


settings = Settings()

# Final validation: Ensure production safety
if settings.ENVIRONMENT in ("production", "staging"):
    if settings.DEBUG:
        raise RuntimeError(
            f"FATAL: DEBUG=True detected in {settings.ENVIRONMENT} environment. "
            "This is a production safety violation. Update .env and restart."
        )


def get_settings() -> Settings:
    """Get application settings."""
    return settings

