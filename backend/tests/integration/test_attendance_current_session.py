"""Tests for GET /attendance/current-session endpoint."""

import pytest
from uuid import uuid4
from datetime import datetime, timezone, timedelta
from fastapi import status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app
from app.models.user import User
from app.models.session import Session, SessionStatus
from app.models.attendance import AttendanceRecord, AttendanceStatus
from app.core.security import create_access_token, hash_password


@pytest.fixture
async def member_user(test_db):
    """Create a test member user."""
    user = User(
        id=uuid4(),
        full_name="Test Member",
        email="member@test.com",
        password_hash=hash_password("MemberPass123!"),
        role="member"
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest.fixture
async def admin_user(test_db):
    """Create a test admin user."""
    user = User(
        id=uuid4(),
        full_name="Test Admin",
        email="admin@test.com",
        password_hash=hash_password("AdminPass123!"),
        role="admin"
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest.fixture
async def member_token(member_user):
    """Create JWT token for member."""
    return create_access_token(data={"sub": str(member_user.id)})


@pytest.fixture
async def open_session(test_db, admin_user):
    """Create an open session."""
    session = Session(
        id=uuid4(),
        title="Open Test Session",
        purpose="Testing",
        date=datetime.now(timezone.utc).date(),
        start_time=datetime.now(timezone.utc) - timedelta(hours=1),
        end_time=datetime.now(timezone.utc) + timedelta(hours=1),
        status=SessionStatus.OPEN,
        boundary_type="GEOJSON",
        geojson={"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]},
        created_by=admin_user.id,
    )
    test_db.add(session)
    await test_db.commit()
    await test_db.refresh(session)
    return session


@pytest.fixture
async def closed_session(test_db, admin_user):
    """Create a closed session."""
    session = Session(
        id=uuid4(),
        title="Closed Test Session",
        purpose="Testing",
        date=datetime.now(timezone.utc).date(),
        start_time=datetime.now(timezone.utc) - timedelta(hours=2),
        end_time=datetime.now(timezone.utc) - timedelta(hours=1),
        status=SessionStatus.CLOSED,
        boundary_type="GEOJSON",
        geojson={"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]},
        created_by=admin_user.id,
    )
    test_db.add(session)
    await test_db.commit()
    await test_db.refresh(session)
    return session


@pytest.fixture
async def active_attendance(test_db, member_user, open_session):
    """Create an active (unchecked-out) attendance record."""
    attendance = AttendanceRecord(
        id=uuid4(),
        session_id=open_session.id,
        member_id=member_user.id,
        check_in_time=datetime.now(timezone.utc),
        latitude=0.5,
        longitude=0.5,
        gps_accuracy_meters=10.0,
        distance_meters=5.0,
        photo_path="/tmp/test.jpg",
        checked_out=False,
        check_out_time=None,
        final_status=AttendanceStatus.PRESENT,
    )
    test_db.add(attendance)
    await test_db.commit()
    await test_db.refresh(attendance)
    return attendance


@pytest.mark.asyncio
async def test_get_current_session_with_active_attendance(
    client: AsyncClient,
    member_token: str,
    active_attendance: AttendanceRecord,
    open_session: Session,
):
    """Test that endpoint returns current session when member has active check-in."""
    response = await client.get(
        "/attendance/current-session",
        headers={"Authorization": f"Bearer {member_token}"},
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data is not None
    assert data["session_id"] == str(open_session.id)
    assert data["session_title"] == "Open Test Session"


@pytest.mark.asyncio
async def test_get_current_session_no_active_attendance(
    client: AsyncClient,
    member_token: str,
):
    """Test that endpoint returns null when member has no active check-in."""
    response = await client.get(
        "/attendance/current-session",
        headers={"Authorization": f"Bearer {member_token}"},
    )
    
    assert response.status_code == status.HTTP_200_OK
    assert response.json() is None


@pytest.mark.asyncio
async def test_get_current_session_closed_session(
    client: AsyncClient,
    test_db: AsyncSession,
    member_user: User,
    member_token: str,
    closed_session: Session,
):
    """Test that endpoint returns null when session is closed, even if attendance exists."""
    # Create attendance record in a closed session
    attendance = AttendanceRecord(
        id=uuid4(),
        session_id=closed_session.id,
        member_id=member_user.id,
        check_in_time=datetime.now(timezone.utc) - timedelta(hours=1),
        latitude=0.5,
        longitude=0.5,
        gps_accuracy_meters=10.0,
        distance_meters=5.0,
        photo_path="/tmp/test.jpg",
        checked_out=False,
        check_out_time=None,
        final_status=AttendanceStatus.PRESENT,
    )
    test_db.add(attendance)
    await test_db.commit()
    
    response = await client.get(
        "/attendance/current-session",
        headers={"Authorization": f"Bearer {member_token}"},
    )
    
    assert response.status_code == status.HTTP_200_OK
    # Should return null because session is not open
    assert response.json() is None


@pytest.mark.asyncio
async def test_get_current_session_checked_out(
    client: AsyncClient,
    test_db: AsyncSession,
    member_user: User,
    member_token: str,
    open_session: Session,
):
    """Test that endpoint returns null when attendance is checked out."""
    # Create a checked-out attendance record
    attendance = AttendanceRecord(
        id=uuid4(),
        session_id=open_session.id,
        member_id=member_user.id,
        check_in_time=datetime.now(timezone.utc) - timedelta(hours=1),
        check_out_time=datetime.now(timezone.utc),
        latitude=0.5,
        longitude=0.5,
        gps_accuracy_meters=10.0,
        distance_meters=5.0,
        photo_path="/tmp/test.jpg",
        checked_out=True,
        attendance_duration_minutes=60,
        final_status=AttendanceStatus.PRESENT,
    )
    test_db.add(attendance)
    await test_db.commit()
    
    response = await client.get(
        "/attendance/current-session",
        headers={"Authorization": f"Bearer {member_token}"},
    )
    
    assert response.status_code == status.HTTP_200_OK
    # Should return null because attendance is checked out
    assert response.json() is None


@pytest.mark.asyncio
async def test_get_current_session_most_recent_active(
    client: AsyncClient,
    test_db: AsyncSession,
    member_user: User,
    member_token: str,
    admin_user: User,
    open_session: Session,
):
    """Test that endpoint returns the most recent active check-in when multiple exist."""
    # Create first attendance (older)
    older_attendance = AttendanceRecord(
        id=uuid4(),
        session_id=open_session.id,
        member_id=member_user.id,
        check_in_time=datetime.now(timezone.utc) - timedelta(hours=2),
        latitude=0.5,
        longitude=0.5,
        gps_accuracy_meters=10.0,
        distance_meters=5.0,
        photo_path="/tmp/test1.jpg",
        checked_out=False,
        check_out_time=None,
        final_status=AttendanceStatus.PRESENT,
    )
    test_db.add(older_attendance)
    await test_db.commit()
    
    # Create a second session for the newer attendance
    newer_session = Session(
        id=uuid4(),
        title="Newer Session",
        purpose="Testing",
        date=datetime.now(timezone.utc).date(),
        start_time=datetime.now(timezone.utc) - timedelta(minutes=30),
        end_time=datetime.now(timezone.utc) + timedelta(hours=1),
        status=SessionStatus.OPEN,
        boundary_type="GEOJSON",
        geojson={"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]},
        created_by=admin_user.id,
    )
    test_db.add(newer_session)
    await test_db.commit()
    
    # Create newer attendance
    newer_attendance = AttendanceRecord(
        id=uuid4(),
        session_id=newer_session.id,
        member_id=member_user.id,
        check_in_time=datetime.now(timezone.utc),
        latitude=0.5,
        longitude=0.5,
        gps_accuracy_meters=10.0,
        distance_meters=5.0,
        photo_path="/tmp/test2.jpg",
        checked_out=False,
        check_out_time=None,
        final_status=AttendanceStatus.PRESENT,
    )
    test_db.add(newer_attendance)
    await test_db.commit()
    
    response = await client.get(
        "/attendance/current-session",
        headers={"Authorization": f"Bearer {member_token}"},
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    # Should return the newer session
    assert data is not None
    assert data["session_id"] == str(newer_session.id)
    assert data["session_title"] == "Newer Session"


@pytest.mark.asyncio
async def test_get_current_session_requires_auth(client: AsyncClient):
    """Test that endpoint requires authentication."""
    response = await client.get("/attendance/current-session")
    
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
