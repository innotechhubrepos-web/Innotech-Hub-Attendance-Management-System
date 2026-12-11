"""
Integration tests for emergency tickets API.
Tests the complete workflow: create, list, approve, reject, cancel.
"""
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from uuid import uuid4
from datetime import datetime, timezone

from app.main import app
from app.models.emergency_ticket import EmergencyTicket, TicketStatus
from app.models.attendance import AttendanceRecord, AttendanceStatus
from app.models.user import User
from app.core.database import get_db
from app.core.security import hash_password, create_access_token


@pytest.fixture
async def override_get_db(test_db):
    """Override get_db dependency - creates fresh session per request."""
    # Access the async engine from the session's internal bind attribute
    engine = getattr(test_db, '_async_engine', None) or getattr(test_db, 'bind', None)
    
    if engine is None:
        # Fallback: try to get from get_bind()
        bind = test_db.get_bind()
        if hasattr(bind, '_proxied'):
            # It's an AsyncConnection, get its engine
            engine = bind._proxied.engine if hasattr(bind._proxied, 'engine') else bind._proxied
        else:
            engine = bind
    
    async def _override_get_db():
        # Create a new session for each request (mimics production behavior)
        async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with async_session_maker() as session:
            yield session
            await session.close()
    
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.fixture
async def test_member_user2(test_db):
    """Create a second test member user."""
    user = User(
        id=uuid4(),
        full_name="Test Member 2",
        email="member2@test.com",
        password_hash=hash_password("MemberPass123!"),
        role="member"
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest.fixture
def admin_token(test_admin_user):
    """Get admin JWT token."""
    return create_access_token({"sub": str(test_admin_user.id)})


@pytest.fixture
def member_token(test_member_user):
    """Get member JWT token."""
    return create_access_token({"sub": str(test_member_user.id)})


@pytest.fixture
def member2_token(test_member_user2):
    """Get second member JWT token."""
    return create_access_token({"sub": str(test_member_user2.id)})


@pytest.fixture
async def active_attendance(test_db, test_session, test_member_user):
    """Create an active attendance record for testing."""
    attendance = AttendanceRecord(
        id=uuid4(),
        session_id=test_session.id,
        member_id=test_member_user.id,
        latitude=40.7128,
            longitude=-74.0060,
            gps_accuracy_meters=10.0,
            distance_meters=5.0,
            photo_path="/test/path.jpg",
            final_status=AttendanceStatus.PRESENT
    )
    test_db.add(attendance)
    await test_db.commit()
    await test_db.refresh(attendance)
    return str(attendance.id)


class TestCreateTicket:
    """Tests for POST /tickets"""
    
    @pytest.mark.asyncio
    async def test_create_ticket_success(self, override_get_db, active_attendance: str, member_token: str):
        """Member can create emergency ticket for their active attendance."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/tickets",
                json={
                    "attendance_id": active_attendance,
                    "reason": "Medical emergency",
                    "description": "Need to leave early for doctor appointment"
                },
                headers={"Authorization": f"Bearer {member_token}"}
            )
            
            assert response.status_code == 201
            data = response.json()
            assert data["success"] is True
            assert "ticket_id" in data["data"]
            assert data["data"]["status"] == "PENDING"
    
    @pytest.mark.asyncio
    async def test_create_ticket_duplicate_pending(self, override_get_db, active_attendance: str, member_token: str):
        """Cannot create duplicate PENDING ticket for same attendance."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # Create first ticket
            await client.post(
                "/tickets",
                json={
                    "attendance_id": active_attendance,
                    "reason": "Medical emergency",
                    "description": "First ticket"
                },
                headers={"Authorization": f"Bearer {member_token}"}
            )
            
            # Try to create second ticket
            response = await client.post(
                "/tickets",
                json={
                    "attendance_id": active_attendance,
                    "reason": "Family emergency",
                    "description": "Second ticket"
                },
                headers={"Authorization": f"Bearer {member_token}"}
            )
            
            assert response.status_code == 409
            data = response.json()["detail"]
            assert data["success"] is False
            assert data["error_code"] == "EMERGENCY_TICKET_EXISTS"
    
    @pytest.mark.asyncio
    async def test_create_ticket_invalid_attendance(self, override_get_db, member_token: str):
        """Cannot create ticket for non-existent attendance."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/tickets",
                json={
                    "attendance_id": "00000000-0000-0000-0000-000000000000",
                    "reason": "Medical emergency",
                    "description": "Test"
                },
                headers={"Authorization": f"Bearer {member_token}"}
            )
            
            assert response.status_code == 404
            data = response.json()["detail"]
            assert data["error_code"] == "ATTENDANCE_NOT_FOUND"
    
    @pytest.mark.asyncio
    async def test_create_ticket_description_too_long(self, override_get_db, active_attendance: str, member_token: str):
        """Description must not exceed 100 characters."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/tickets",
                json={
                    "attendance_id": active_attendance,
                    "reason": "Medical emergency",
                    "description": "A" * 101  # 101 characters
                },
                headers={"Authorization": f"Bearer {member_token}"}
            )
            
            assert response.status_code == 422


class TestListTickets:
    """Tests for GET /tickets"""
    
    @pytest.mark.asyncio
    async def test_list_tickets_admin_sees_all(self, test_db, override_get_db, admin_token: str):
        """Admin can see all tickets."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/tickets",
                headers={"Authorization": f"Bearer {admin_token}"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert isinstance(data["data"], list)
    
    @pytest.mark.asyncio
    async def test_list_tickets_member_sees_own(self, test_db, override_get_db, member_token: str, active_attendance: str):
        """Member can only see their own tickets."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # Create ticket
            await client.post(
                "/tickets",
                json={
                    "attendance_id": active_attendance,
                    "reason": "Medical emergency",
                    "description": "Test"
                },
                headers={"Authorization": f"Bearer {member_token}"}
            )
            
            # List tickets
            response = await client.get(
                "/tickets",
                headers={"Authorization": f"Bearer {member_token}"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert len(data["data"]) >= 1
    
    @pytest.mark.asyncio
    async def test_list_tickets_filter_by_status(self, override_get_db, admin_token: str):
        """Can filter tickets by status."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/tickets?status=PENDING",
                headers={"Authorization": f"Bearer {admin_token}"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True


class TestApproveTicket:
    """Tests for POST /tickets/{id}/approve"""
    
    @pytest.mark.asyncio
    async def test_approve_ticket_success(self, override_get_db, active_attendance: str, member_token: str, admin_token: str):
        """Admin can approve pending ticket."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # Create ticket
            response = await client.post(
                "/tickets",
                json={
                    "attendance_id": active_attendance,
                    "reason": "Medical emergency",
                    "description": "Test"
                },
                headers={"Authorization": f"Bearer {member_token}"}
            )
            ticket_id = response.json()["data"]["ticket_id"]
            
            # Approve ticket
            response = await client.post(
                f"/tickets/{ticket_id}/approve",
                json={"admin_notes": "Approved for medical reasons"},
                headers={"Authorization": f"Bearer {admin_token}"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
    
    @pytest.mark.asyncio
    async def test_approve_ticket_member_forbidden(self, override_get_db, active_attendance: str, member_token: str):
        """Member cannot approve tickets."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # Create ticket
            response = await client.post(
                "/tickets",
                json={
                    "attendance_id": active_attendance,
                    "reason": "Medical emergency",
                    "description": "Test"
                },
                headers={"Authorization": f"Bearer {member_token}"}
            )
            ticket_id = response.json()["data"]["ticket_id"]
            
            # Try to approve own ticket
            response = await client.post(
                f"/tickets/{ticket_id}/approve",
                headers={"Authorization": f"Bearer {member_token}"}
            )
            
            assert response.status_code == 403


class TestRejectTicket:
    """Tests for POST /tickets/{id}/reject"""
    
    @pytest.mark.asyncio
    async def test_reject_ticket_success(self, override_get_db, active_attendance: str, member_token: str, admin_token: str):
        """Admin can reject pending ticket."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # Create ticket
            response = await client.post(
                "/tickets",
                json={
                    "attendance_id": active_attendance,
                    "reason": "Medical emergency",
                    "description": "Test"
                },
                headers={"Authorization": f"Bearer {member_token}"}
            )
            ticket_id = response.json()["data"]["ticket_id"]
            
            # Reject ticket
            response = await client.post(
                f"/tickets/{ticket_id}/reject",
                json={"admin_notes": "Insufficient reason"},
                headers={"Authorization": f"Bearer {admin_token}"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
    
    @pytest.mark.asyncio
    async def test_reject_ticket_requires_notes(self, override_get_db, active_attendance: str, member_token: str, admin_token: str):
        """Rejection requires admin_notes."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # Create ticket
            response = await client.post(
                "/tickets",
                json={
                    "attendance_id": active_attendance,
                    "reason": "Medical emergency",
                    "description": "Test"
                },
                headers={"Authorization": f"Bearer {member_token}"}
            )
            ticket_id = response.json()["data"]["ticket_id"]
            
            # Try to reject without notes
            response = await client.post(
                f"/tickets/{ticket_id}/reject",
                json={},
                headers={"Authorization": f"Bearer {admin_token}"}
            )
            
            assert response.status_code == 422


class TestCancelTicket:
    """Tests for POST /tickets/{id}/cancel"""
    
    @pytest.mark.asyncio
    async def test_cancel_ticket_success(self, override_get_db, active_attendance: str, member_token: str):
        """Member can cancel their own pending ticket."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # Create ticket
            response = await client.post(
                "/tickets",
                json={
                    "attendance_id": active_attendance,
                    "reason": "Medical emergency",
                    "description": "Test"
                },
                headers={"Authorization": f"Bearer {member_token}"}
            )
            ticket_id = response.json()["data"]["ticket_id"]
            
            # Cancel ticket
            response = await client.post(
                f"/tickets/{ticket_id}/cancel",
                headers={"Authorization": f"Bearer {member_token}"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
    
    @pytest.mark.asyncio
    async def test_cancel_ticket_other_member_forbidden(self, override_get_db, active_attendance: str, member_token: str, member2_token: str):
        """Member cannot cancel another member's ticket."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # Create ticket as member1
            response = await client.post(
                "/tickets",
                json={
                    "attendance_id": active_attendance,
                    "reason": "Medical emergency",
                    "description": "Test"
                },
                headers={"Authorization": f"Bearer {member_token}"}
            )
            ticket_id = response.json()["data"]["ticket_id"]
            
            # Try to cancel as member2
            response = await client.post(
                f"/tickets/{ticket_id}/cancel",
                headers={"Authorization": f"Bearer {member2_token}"}
            )
            
            assert response.status_code == 404  # Appears as not found for security



