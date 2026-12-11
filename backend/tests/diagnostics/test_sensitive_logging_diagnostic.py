"""
Sensitive Logging Diagnostic Test
Tests whether passwords, JWTs, secrets, and PII are logged when DEBUG is enabled.

This diagnostic does NOT modify logging code - it only captures what gets logged.
"""

import asyncio
import logging
import json
import sys
from io import StringIO
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.main import app
from app.core.database import get_db
from app.core.config import settings
from app.models.user import User, UserRole
from app.core.security import get_password_hash


# Capture all log output
class LogCapture:
    """Captures all log output from all loggers."""
    
    def __init__(self):
        self.records: List[logging.LogRecord] = []
        self.handler = logging.Handler()
        self.handler.emit = self._emit
        
    def _emit(self, record: logging.LogRecord):
        """Capture log record."""
        self.records.append(record)
    
    def start(self):
        """Start capturing logs."""
        # Add handler to root logger and all existing loggers
        root_logger = logging.getLogger()
        root_logger.addHandler(self.handler)
        root_logger.setLevel(logging.DEBUG)
        
        # Also capture from FastAPI/Uvicorn/SQLAlchemy loggers
        for logger_name in ['uvicorn', 'uvicorn.access', 'sqlalchemy', 'sqlalchemy.engine', 'fastapi']:
            logger = logging.getLogger(logger_name)
            logger.addHandler(self.handler)
            logger.setLevel(logging.DEBUG)
    
    def stop(self):
        """Stop capturing logs."""
        root_logger = logging.getLogger()
        root_logger.removeHandler(self.handler)
    
    def get_logs(self) -> str:
        """Get all captured logs as formatted string."""
        lines = []
        for record in self.records:
            msg = record.getMessage()
            lines.append(f"[{record.levelname:8}] {record.name:30} | {msg}")
        return "\n".join(lines)
    
    def get_raw_logs(self) -> List[str]:
        """Get raw log messages."""
        return [record.getMessage() for record in self.records]
    
    def clear(self):
        """Clear captured logs."""
        self.records = []


@pytest.fixture
async def test_db_session():
    """Create test database session."""
    # Use in-memory SQLite for testing
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
    )
    
    async with engine.begin() as conn:
        # Create tables
        from app.models import user, attendance, presence_event
        await conn.run_sync(user.Base.metadata.create_all)
    
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        yield session


@pytest.fixture
async def test_user(test_db_session):
    """Create test user in database."""
    user_obj = User(
        email="testuser@example.com",
        full_name="Test User",
        password_hash=get_password_hash("testpassword123"),
        role=UserRole.MEMBER,
        failed_login_attempts=0,
        account_locked_until=None,
        jwt_revoked_at=None
    )
    test_db_session.add(user_obj)
    await test_db_session.commit()
    await test_db_session.refresh(user_obj)
    return user_obj


@pytest.fixture
def log_capture():
    """Fixture for log capture."""
    capture = LogCapture()
    capture.start()
    yield capture
    capture.stop()


@pytest.mark.asyncio
async def test_debug_enabled(log_capture):
    """Verify DEBUG and LOG_LEVEL settings."""
    print("\n" + "="*80)
    print("CONFIGURATION CHECK")
    print("="*80)
    print(f"DEBUG: {settings.DEBUG}")
    print(f"LOG_LEVEL: {settings.LOG_LEVEL}")
    print(f"ENVIRONMENT: {settings.ENVIRONMENT}")
    print(f"DEBUG mode in FastAPI app: {app.debug}")
    
    assert settings.DEBUG is True, "DEBUG must be enabled for this diagnostic"
    assert settings.LOG_LEVEL == "DEBUG", "LOG_LEVEL must be DEBUG for this diagnostic"


@pytest.mark.asyncio
async def test_login_with_password_logging(log_capture, test_db_session):
    """
    Test 1: Check if passwords are logged in authentication requests.
    
    Sensitive data at risk:
    - Plain text password in request body
    - User email (PII)
    - Login attempt details
    """
    print("\n" + "="*80)
    print("TEST 1: LOGIN REQUEST WITH PASSWORD")
    print("="*80)
    
    # Create test user
    user_obj = User(
        email="login_test@example.com",
        full_name="Login Test User",
        password_hash=get_password_hash("secretpassword123"),
        role=UserRole.MEMBER,
        failed_login_attempts=0,
        account_locked_until=None,
        jwt_revoked_at=None
    )
    test_db_session.add(user_obj)
    await test_db_session.commit()
    
    # Override the database dependency
    async def override_get_db():
        yield test_db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    log_capture.clear()
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/auth/login",
            json={
                "email": "login_test@example.com",
                "password": "secretpassword123"
            }
        )
    
    logs = log_capture.get_raw_logs()
    logs_text = log_capture.get_logs()
    
    print(f"\nResponse status: {response.status_code}")
    print(f"Number of log entries captured: {len(logs)}")
    
    # Check for sensitive data in logs
    password_exposed = any("secretpassword123" in log for log in logs)
    email_exposed = any("login_test@example.com" in log for log in logs)
    
    print(f"\n--- LOG ANALYSIS ---")
    print(f"Password in logs: {'✗ YES - SECURITY ISSUE!' if password_exposed else '✓ No'}")
    print(f"Email in logs: {'? YES - Might be expected' if email_exposed else '✓ No'}")
    
    if logs_text:
        print(f"\n--- CAPTURED LOGS ({len(logs)} entries) ---")
        print(logs_text[:2000])  # First 2000 chars
        if len(logs_text) > 2000:
            print(f"\n... (truncated, {len(logs_text) - 2000} more chars)")
    
    app.dependency_overrides.clear()
    
    return {
        "test": "login_with_password",
        "password_exposed": password_exposed,
        "email_exposed": email_exposed,
        "log_count": len(logs),
        "sample_logs": logs[:5]
    }


@pytest.mark.asyncio
async def test_jwt_token_in_headers(log_capture, test_db_session):
    """
    Test 2: Check if JWT tokens in Authorization headers are logged.
    
    Sensitive data at risk:
    - JWT token in Authorization header
    - Bearer token value
    """
    print("\n" + "="*80)
    print("TEST 2: JWT TOKEN IN AUTHORIZATION HEADER")
    print("="*80)
    
    # Create test user
    user_obj = User(
        email="jwt_test@example.com",
        full_name="JWT Test User",
        password_hash=get_password_hash("testpass123"),
        role=UserRole.MEMBER,
        failed_login_attempts=0,
        account_locked_until=None,
        jwt_revoked_at=None
    )
    test_db_session.add(user_obj)
    await test_db_session.commit()
    
    # Override dependencies
    async def override_get_db():
        yield test_db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    log_capture.clear()
    
    # Simulate JWT token (using a fake one for testing)
    fake_jwt_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZXN0LXVzZXIifQ.test_signature_12345"
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/me",
            headers={
                "Authorization": f"Bearer {fake_jwt_token}"
            }
        )
    
    logs = log_capture.get_raw_logs()
    logs_text = log_capture.get_logs()
    
    print(f"\nResponse status: {response.status_code}")
    print(f"Number of log entries captured: {len(logs)}")
    
    # Check for token exposure
    token_exposed = any(fake_jwt_token in log for log in logs)
    bearer_exposed = any("Bearer " in log and fake_jwt_token.split(".")[-1] in log for log in logs)
    
    print(f"\n--- LOG ANALYSIS ---")
    print(f"JWT Token in logs: {'✗ YES - SECURITY ISSUE!' if token_exposed else '✓ No'}")
    print(f"Bearer header exposed: {'✗ YES - SECURITY ISSUE!' if bearer_exposed else '✓ No'}")
    
    if logs_text:
        print(f"\n--- CAPTURED LOGS ({len(logs)} entries) ---")
        print(logs_text[:2000])
        if len(logs_text) > 2000:
            print(f"\n... (truncated, {len(logs_text) - 2000} more chars)")
    
    app.dependency_overrides.clear()
    
    return {
        "test": "jwt_token_in_headers",
        "token_exposed": token_exposed,
        "bearer_exposed": bearer_exposed,
        "log_count": len(logs),
        "sample_logs": logs[:5]
    }


@pytest.mark.asyncio
async def test_query_parameters_with_secrets(log_capture):
    """
    Test 3: Check if API keys or tokens in query parameters are logged.
    
    Sensitive data at risk:
    - API key in query string
    - Token parameter values
    - Secret values in URLs
    """
    print("\n" + "="*80)
    print("TEST 3: QUERY PARAMETERS WITH SECRETS")
    print("="*80)
    
    log_capture.clear()
    
    fake_api_key = "sk_test_abc123def456ghi789"
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            f"/health?api_key={fake_api_key}",
            headers={}
        )
    
    logs = log_capture.get_raw_logs()
    logs_text = log_capture.get_logs()
    
    print(f"\nResponse status: {response.status_code}")
    print(f"Number of log entries captured: {len(logs)}")
    
    # Check for query parameter exposure
    api_key_exposed = any(fake_api_key in log for log in logs)
    query_param_exposed = any("api_key=" in log for log in logs)
    
    print(f"\n--- LOG ANALYSIS ---")
    print(f"API Key in logs: {'✗ YES - SECURITY ISSUE!' if api_key_exposed else '✓ No'}")
    print(f"Query params in logs: {'? YES - Might be expected' if query_param_exposed else '✓ No'}")
    
    if logs_text:
        print(f"\n--- CAPTURED LOGS ({len(logs)} entries) ---")
        print(logs_text[:2000])
        if len(logs_text) > 2000:
            print(f"\n... (truncated, {len(logs_text) - 2000} more chars)")
    
    return {
        "test": "query_parameters_with_secrets",
        "api_key_exposed": api_key_exposed,
        "query_param_exposed": query_param_exposed,
        "log_count": len(logs),
        "sample_logs": logs[:5]
    }


@pytest.mark.asyncio
async def test_request_response_body_logging(log_capture):
    """
    Test 4: Check if full request/response bodies are logged.
    
    Sensitive data at risk:
    - Request body contents
    - Response body with user data
    - Form parameters
    """
    print("\n" + "="*80)
    print("TEST 4: REQUEST/RESPONSE BODY LOGGING")
    print("="*80)
    
    log_capture.clear()
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/")
    
    logs = log_capture.get_raw_logs()
    logs_text = log_capture.get_logs()
    
    print(f"\nResponse status: {response.status_code}")
    print(f"Number of log entries captured: {len(logs)}")
    
    # Check for body logging
    body_logged = any("message" in log.lower() or "docs" in log.lower() for log in logs)
    request_body_logged = any("POST" in log or "PUT" in log or "body" in log.lower() for log in logs)
    
    print(f"\n--- LOG ANALYSIS ---")
    print(f"Response body in logs: {'? YES - Might be expected' if body_logged else '✓ No'}")
    print(f"Request method logged: {'✓ Yes' if request_body_logged else '✓ No'}")
    
    if logs_text:
        print(f"\n--- CAPTURED LOGS ({len(logs)} entries) ---")
        print(logs_text[:2000])
        if len(logs_text) > 2000:
            print(f"\n... (truncated, {len(logs_text) - 2000} more chars)")
    
    return {
        "test": "request_response_body_logging",
        "body_logged": body_logged,
        "request_method_logged": request_body_logged,
        "log_count": len(logs),
        "sample_logs": logs[:5]
    }


# Run all tests and generate report
@pytest.mark.asyncio
async def test_generate_diagnostic_report(
    log_capture,
    test_db_session,
):
    """
    Run all diagnostic tests and generate comprehensive report.
    """
    print("\n" + "="*100)
    print("SENSITIVE LOGGING VERIFICATION DIAGNOSTIC REPORT")
    print("="*100)
    print(f"Generated: {datetime.now().isoformat()}")
    print(f"Environment: {settings.ENVIRONMENT}")
    print(f"DEBUG: {settings.DEBUG}")
    print(f"LOG_LEVEL: {settings.LOG_LEVEL}")
    
    # Run all tests
    test_results = []
    
    # Test 1
    try:
        result = await test_login_with_password_logging(log_capture, test_db_session)
        test_results.append(result)
    except Exception as e:
        print(f"Test 1 error: {e}")
        test_results.append({"test": "login_with_password", "error": str(e)})
    
    # Test 2
    try:
        result = await test_jwt_token_in_headers(log_capture, test_db_session)
        test_results.append(result)
    except Exception as e:
        print(f"Test 2 error: {e}")
        test_results.append({"test": "jwt_token_in_headers", "error": str(e)})
    
    # Test 3
    try:
        result = await test_query_parameters_with_secrets(log_capture)
        test_results.append(result)
    except Exception as e:
        print(f"Test 3 error: {e}")
        test_results.append({"test": "query_parameters_with_secrets", "error": str(e)})
    
    # Test 4
    try:
        result = await test_request_response_body_logging(log_capture)
        test_results.append(result)
    except Exception as e:
        print(f"Test 4 error: {e}")
        test_results.append({"test": "request_response_body_logging", "error": str(e)})
    
    print("\n" + "="*100)
    print("TEST SUMMARY")
    print("="*100)
    for result in test_results:
        print(f"\nTest: {result.get('test', 'unknown')}")
        if 'error' in result:
            print(f"  Status: ERROR - {result['error']}")
        else:
            for key, value in result.items():
                if key not in ['test', 'sample_logs']:
                    print(f"  {key}: {value}")


if __name__ == "__main__":
    # Run with: pytest backend/tests/diagnostics/test_sensitive_logging_diagnostic.py -v -s
    pytest.main([__file__, "-v", "-s"])
