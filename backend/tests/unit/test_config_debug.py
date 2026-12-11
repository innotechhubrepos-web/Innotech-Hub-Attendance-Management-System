"""Tests for DEBUG configuration environment awareness."""

import os
import pytest
from pydantic import ValidationError


def test_debug_allowed_in_development():
    """Test that DEBUG=True is allowed in development environment."""
    os.environ["ENVIRONMENT"] = "development"
    os.environ["DEBUG"] = "true"
    
    # Reimport to reload settings
    import importlib
    from app.core import config
    importlib.reload(config)
    
    settings = config.Settings()
    assert settings.DEBUG is True
    assert settings.ENVIRONMENT == "development"


def test_debug_false_in_development():
    """Test that DEBUG=False is allowed in development environment."""
    os.environ["ENVIRONMENT"] = "development"
    os.environ["DEBUG"] = "false"
    
    import importlib
    from app.core import config
    importlib.reload(config)
    
    settings = config.Settings()
    assert settings.DEBUG is False
    assert settings.ENVIRONMENT == "development"


def test_debug_rejected_in_production():
    """Test that DEBUG=True raises error in production environment."""
    os.environ["ENVIRONMENT"] = "production"
    os.environ["DEBUG"] = "true"
    
    import importlib
    from app.core import config
    
    # This should raise ValidationError during settings validation
    with pytest.raises((RuntimeError, ValidationError)):
        importlib.reload(config)


def test_debug_rejected_in_staging():
    """Test that DEBUG=True raises error in staging environment."""
    os.environ["ENVIRONMENT"] = "staging"
    os.environ["DEBUG"] = "true"
    
    import importlib
    from app.core import config
    
    # This should raise ValidationError during settings validation
    with pytest.raises((RuntimeError, ValidationError)):
        importlib.reload(config)


def test_debug_false_allowed_in_production():
    """Test that DEBUG=False is allowed in production environment."""
    os.environ["ENVIRONMENT"] = "production"
    os.environ["DEBUG"] = "false"
    
    import importlib
    from app.core import config
    importlib.reload(config)
    
    settings = config.Settings()
    assert settings.DEBUG is False
    assert settings.ENVIRONMENT == "production"


def test_debug_false_allowed_in_staging():
    """Test that DEBUG=False is allowed in staging environment."""
    os.environ["ENVIRONMENT"] = "staging"
    os.environ["DEBUG"] = "false"
    
    import importlib
    from app.core import config
    importlib.reload(config)
    
    settings = config.Settings()
    assert settings.DEBUG is False
    assert settings.ENVIRONMENT == "staging"


def test_invalid_environment_value():
    """Test that invalid ENVIRONMENT values are handled."""
    os.environ["ENVIRONMENT"] = "invalid_env"
    os.environ["DEBUG"] = "true"
    
    import importlib
    from app.core import config
    importlib.reload(config)
    
    # Should allow DEBUG=True since not in production/staging
    settings = config.Settings()
    assert settings.DEBUG is True
    assert settings.ENVIRONMENT == "invalid_env"


def test_debug_default_value():
    """Test DEBUG default value is True when not specified."""
    # Clear DEBUG env var to test default
    if "DEBUG" in os.environ:
        del os.environ["DEBUG"]
    os.environ["ENVIRONMENT"] = "development"
    
    import importlib
    from app.core import config
    importlib.reload(config)
    
    settings = config.Settings()
    assert settings.DEBUG is True  # Default should be True
