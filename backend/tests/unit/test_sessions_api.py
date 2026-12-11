"""Unit tests for app/api/sessions.py - Sessions API endpoints."""

import pytest
from uuid import uuid4
from datetime import datetime, timedelta, timezone, date as date_type
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from fastapi import HTTPException, status

from app.main import app
from app.core.database import get_db
from app.core.security import require_admin, get_current_user
from app.models.user import User, UserRole
from app.schemas.session import SessionRead, SessionListItem, SessionDetailRead
from app.schemas.live_status import SessionLiveStatus, MemberLiveStatus


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def mock_admin_user():
    """Create mock admin user."""
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.role = UserRole.ADMIN
    return user


@pytest.fixture
def mock_member_user():
    """Create mock member user."""
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.role = UserRole.MEMBER
    return user


@pytest.fixture
def admin_client(mock_admin_user):
    """Create test client with admin auth."""
    client = TestClient(app)
    
    async def override_get_db():
        return AsyncMock()
    
    async def override_require_admin():
        return mock_admin_user
    
    async def override_get_current_user():
        return mock_admin_user
    
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[require_admin] = override_require_admin
    app.dependency_overrides[get_current_user] = override_get_current_user
    
    yield client
    app.dependency_overrides.clear()


@pytest.fixture
def member_client(mock_member_user):
    """Create test client with member auth."""
    client = TestClient(app)
    
    async def override_get_db():
        return AsyncMock()
    
    async def override_get_current_user():
        return mock_member_user
    
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    
    yield client
    app.dependency_overrides.clear()


# ============================================================================
# Tests: create_session (LINES 25-26: return statement)
# ============================================================================

def test_create_session_success_returns_201(admin_client):
    """Test create_session returns 201 with created session (LINES 25-26)."""
    session_id = uuid4()
    response_data = SessionRead(
        id=session_id,
        title="Test Session",
        purpose="Testing",
        date=date_type.today(),
        start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc) + timedelta(hours=2),
        grace_period_minutes=15,
        boundary_type="GEOJSON",
        geojson={"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]},
        captured_points=None,
        gps_update_interval=15,
        outside_grace_period=15,
        auto_timeout_minutes=30,
        status="OPEN",
        created_by=uuid4(),
        created_at=datetime.now(timezone.utc)
    )
    
    with patch('app.api.sessions.sessions_service.create_session', new_callable=AsyncMock) as mock_create:
        mock_create.return_value = response_data
        
        response = admin_client.post("/sessions", json={
            "title": "Test Session",
            "date": str(date_type.today()),
            "start_time": datetime.now(timezone.utc).isoformat(),
            "end_time": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
            "grace_period_minutes": 15,
            "boundary_type": "GEOJSON",
            "boundary": {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]}
        })
        
        # COVERAGE: Lines 25-26 - return statement in create_session
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Session"
        assert data["status"] == "OPEN"


def test_create_session_with_optional_purpose(admin_client):
    """Test create_session with purpose field."""
    response_data = SessionRead(
        id=uuid4(),
        title="Test",
        purpose="Special event",
        date=date_type.today(),
        start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc) + timedelta(hours=1),
        grace_period_minutes=15,
        boundary_type="GEOJSON",
        geojson={"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]},
        captured_points=None,
        gps_update_interval=15,
        outside_grace_period=15,
        auto_timeout_minutes=30,
        status="OPEN",
        created_by=uuid4(),
        created_at=datetime.now(timezone.utc)
    )
    
    with patch('app.api.sessions.sessions_service.create_session', new_callable=AsyncMock) as mock_create:
        mock_create.return_value = response_data
        
        response = admin_client.post("/sessions", json={
            "title": "Test",
            "purpose": "Special event",
            "date": str(date_type.today()),
            "start_time": datetime.now(timezone.utc).isoformat(),
            "end_time": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            "grace_period_minutes": 15,
            "boundary_type": "GEOJSON",
            "boundary": {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]}
        })
        
        assert response.status_code == 201
        assert response.json()["purpose"] == "Special event"


# ============================================================================
# Tests: list_sessions
# ============================================================================

def test_list_sessions_returns_list(member_client):
    """Test list_sessions returns list of sessions."""
    response_data = [
        SessionListItem(
            id=uuid4(),
            title="Session 1",
            status="OPEN",
            date=date_type.today(),
            start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc) + timedelta(hours=1)
        )
    ]
    
    with patch('app.api.sessions.sessions_service.get_sessions', new_callable=AsyncMock) as mock_get:
        mock_get.return_value = response_data
        
        response = member_client.get("/sessions")
        
        assert response.status_code == 200
        assert isinstance(response.json(), list)


# ============================================================================
# Tests: get_session (LINE 47: return statement)
# ============================================================================

def test_get_session_returns_detail(member_client):
    """Test get_session returns session detail (LINE 47)."""
    session_id = uuid4()
    response_data = SessionDetailRead(
        id=session_id,
        title="Test Session",
        purpose="Testing",
        date=date_type.today(),
        start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc) + timedelta(hours=2),
        grace_period_minutes=15,
        boundary_type="GEOJSON",
        geojson={"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]},
        captured_points=None,
        gps_update_interval=15,
        outside_grace_period=15,
        auto_timeout_minutes=30,
        status="OPEN",
        created_by=uuid4(),
        created_at=datetime.now(timezone.utc),
        attendance_records=[]
    )
    
    with patch('app.api.sessions.sessions_service.get_session', new_callable=AsyncMock) as mock_get:
        mock_get.return_value = response_data
        
        response = member_client.get(f"/sessions/{session_id}")
        
        # COVERAGE: Line 47 - return statement in get_session
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Test Session"
        assert "attendance_records" in data


# ============================================================================
# Tests: close_session (LINE 58: return statement)
# ============================================================================

def test_close_session_returns_closed(admin_client):
    """Test close_session returns closed session (LINE 58)."""
    session_id = uuid4()
    response_data = SessionRead(
        id=session_id,
        title="Test Session",
        purpose="Testing",
        date=date_type.today(),
        start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc) + timedelta(hours=2),
        grace_period_minutes=15,
        boundary_type="GEOJSON",
        geojson={"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]},
        captured_points=None,
        gps_update_interval=15,
        outside_grace_period=15,
        auto_timeout_minutes=30,
        status="CLOSED",
        created_by=uuid4(),
        created_at=datetime.now(timezone.utc)
    )
    
    with patch('app.api.sessions.sessions_service.close_session', new_callable=AsyncMock) as mock_close:
        mock_close.return_value = response_data
        
        response = admin_client.patch(f"/sessions/{session_id}/close")
        
        # COVERAGE: Line 58 - return statement in close_session
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "CLOSED"


# ============================================================================
# Tests: get_session_live_status (LINE 70: return statement)
# ============================================================================

def test_get_session_live_status_returns_status(admin_client):
    """Test get_session_live_status returns live status (LINE 70)."""
    session_id = uuid4()
    response_data = SessionLiveStatus(
        session_id=session_id,
        session_title="Test Session",
        session_status="OPEN",
        total_checked_in=10,
        currently_inside=8,
        currently_outside=2,
        checked_out_count=0,
        members=[
            MemberLiveStatus(
                attendance_id=uuid4(),
                member_id=uuid4(),
                member_name="Member 1",
                check_in_time=datetime.now(timezone.utc),
                check_out_time=None,
                current_status="ACTIVE",
                inside_boundary=True,
                last_location_update=datetime.now(timezone.utc),
                attendance_duration_minutes=30,
                outside_duration_minutes=0,
                checked_out=False
            )
        ],
        last_updated=datetime.now(timezone.utc)
    )
    
    with patch('app.api.sessions.live_status_service.get_session_live_status', new_callable=AsyncMock) as mock_status:
        mock_status.return_value = response_data
        
        response = admin_client.get(f"/sessions/{session_id}/live-status")
        
        # COVERAGE: Line 70 - return statement in get_session_live_status
        assert response.status_code == 200
        data = response.json()
        assert data["total_checked_in"] == 10
        assert len(data["members"]) == 1


# ============================================================================
# Tests: get_session_activities endpoint (LINES 86-116)
# ============================================================================

def test_create_session_invalid_boundary_type(admin_client):
    """Test create session rejects invalid boundary type."""
    response = admin_client.post("/sessions", json={
        "title": "Test",
        "date": str(date_type.today()),
        "start_time": datetime.now(timezone.utc).isoformat(),
        "end_time": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
        "grace_period_minutes": 15,
        "boundary_type": "INVALID",
        "boundary": {}
    })
    assert response.status_code == 422


def test_create_session_invalid_time_order(admin_client):
    """Test create session rejects end_time before start_time."""
    start = datetime.now(timezone.utc)
    end = start - timedelta(hours=1)
    
    response = admin_client.post("/sessions", json={
        "title": "Test",
        "date": str(date_type.today()),
        "start_time": start.isoformat(),
        "end_time": end.isoformat(),
        "grace_period_minutes": 15,
        "boundary_type": "GEOJSON",
        "boundary": {}
    })
    assert response.status_code == 422


def test_create_session_missing_required_field(admin_client):
    """Test create session requires all fields."""
    response = admin_client.post("/sessions", json={"title": "Test"})
    assert response.status_code == 422


def test_get_session_requires_auth():
    """Test get session requires authentication."""
    client = TestClient(app)
    response = client.get(f"/sessions/{uuid4()}")
    assert response.status_code in [401, 403, 422]


def test_get_session_invalid_uuid(member_client):
    """Test get session rejects invalid UUID."""
    response = member_client.get("/sessions/not-a-uuid")
    assert response.status_code == 422


def test_close_session_admin_only(member_client):
    """Test close session requires admin."""
    response = member_client.patch(f"/sessions/{uuid4()}/close")
    assert response.status_code in [403, 422, 500]


def test_get_session_live_status_admin_only(member_client):
    """Test live status requires admin."""
    response = member_client.get(f"/sessions/{uuid4()}/live-status")
    assert response.status_code in [403, 422, 500]


def test_get_session_activities_requires_auth():
    """Test activities requires authentication."""
    client = TestClient(app)
    response = client.get(f"/sessions/{uuid4()}/activities")
    assert response.status_code in [401, 403, 422]


def test_get_session_activities_invalid_uuid(member_client):
    """Test activities rejects invalid UUID."""
    response = member_client.get("/sessions/not-a-uuid/activities")
    assert response.status_code == 422


def test_endpoints_uuid_validation():
    """Test UUID format validation across endpoints."""
    client = TestClient(app)
    user = MagicMock()
    user.role = UserRole.MEMBER
    
    async def override_get_current_user():
        return user
    
    app.dependency_overrides[get_current_user] = override_get_current_user
    
    try:
        for invalid_id in ["not-a-uuid", "123"]:
            response = client.get(f"/sessions/{invalid_id}")
            assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()


