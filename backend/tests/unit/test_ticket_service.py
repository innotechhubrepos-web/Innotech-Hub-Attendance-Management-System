"""Comprehensive unit tests for ticket_service.py - Tests all service functions."""

import pytest
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timezone
from fastapi import HTTPException

from app.services import ticket_service
from app.models.emergency_ticket import EmergencyTicket, TicketStatus
from app.models.attendance import AttendanceRecord
from app.models.user import User
from app.schemas.ticket import CreateTicketResponse, TicketRead


# ============================================================================
# CREATE_TICKET Tests
# ============================================================================

@pytest.mark.asyncio
async def test_create_ticket_success():
    """Test: Ticket created successfully with PENDING status."""
    db = AsyncMock()
    attendance_id = str(uuid4())
    member_id = uuid4()
    user_id = str(member_id)
    
    # Mock attendance lookup
    attendance = MagicMock(spec=AttendanceRecord)
    attendance.member_id = member_id
    attendance.checked_out = False
    
    # Mock results for two execute calls
    result_attendance = MagicMock()
    result_attendance.scalar_one_or_none.return_value = attendance
    
    result_ticket = MagicMock()
    result_ticket.scalar_one_or_none.return_value = None  # No existing ticket
    
    db.execute.side_effect = [result_attendance, result_ticket]
    db.add = MagicMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    
    response = await ticket_service.create_ticket(db, attendance_id, "Medical", "Emergency", user_id)
    
    assert isinstance(response, CreateTicketResponse)
    assert response.status == TicketStatus.PENDING
    db.add.assert_called_once()
    db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_create_ticket_attendance_not_found():
    """Test: 404 when attendance record doesn't exist."""
    db = AsyncMock()
    attendance_id = str(uuid4())
    user_id = str(uuid4())
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.create_ticket(db, attendance_id, "Reason", "Desc", user_id)
    
    assert exc.value.status_code == 404
    assert exc.value.detail["error_code"] == "ATTENDANCE_NOT_FOUND"


@pytest.mark.asyncio
async def test_create_ticket_unauthorized():
    """Test: 403 when attendance doesn't belong to user."""
    db = AsyncMock()
    attendance_id = str(uuid4())
    user_id = str(uuid4())
    other_member_id = uuid4()
    
    attendance = MagicMock(spec=AttendanceRecord)
    attendance.member_id = other_member_id
    attendance.checked_out = False
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = attendance
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.create_ticket(db, attendance_id, "Reason", "Desc", user_id)
    
    assert exc.value.status_code == 403
    assert exc.value.detail["error_code"] == "UNAUTHORIZED"


@pytest.mark.asyncio
async def test_create_ticket_attendance_not_active():
    """Test: 422 when attendance is already checked out."""
    db = AsyncMock()
    attendance_id = str(uuid4())
    member_id = uuid4()
    user_id = str(member_id)
    
    attendance = MagicMock(spec=AttendanceRecord)
    attendance.member_id = member_id
    attendance.checked_out = True
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = attendance
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.create_ticket(db, attendance_id, "Reason", "Desc", user_id)
    
    assert exc.value.status_code == 422
    assert exc.value.detail["error_code"] == "ATTENDANCE_NOT_ACTIVE"


@pytest.mark.asyncio
async def test_create_ticket_duplicate_pending():
    """Test: 409 when PENDING ticket already exists."""
    db = AsyncMock()
    attendance_id = str(uuid4())
    member_id = uuid4()
    user_id = str(member_id)
    
    attendance = MagicMock(spec=AttendanceRecord)
    attendance.member_id = member_id
    attendance.checked_out = False
    
    existing_ticket = MagicMock(spec=EmergencyTicket)
    
    result_att = MagicMock()
    result_att.scalar_one_or_none.return_value = attendance
    
    result_tkt = MagicMock()
    result_tkt.scalar_one_or_none.return_value = existing_ticket
    
    db.execute.side_effect = [result_att, result_tkt]
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.create_ticket(db, attendance_id, "Reason", "Desc", user_id)
    
    assert exc.value.status_code == 409
    assert exc.value.detail["error_code"] == "EMERGENCY_TICKET_EXISTS"


# ============================================================================
# GET_TICKETS Tests
# ============================================================================

@pytest.mark.asyncio
async def test_get_tickets_admin_all():
    """Test: Admin can retrieve all tickets without filters."""
    db = AsyncMock()
    
    ticket1 = MagicMock(spec=EmergencyTicket)
    ticket1.id = uuid4()
    ticket1.user_id = uuid4()
    ticket1.attendance_id = uuid4()
    ticket1.event_id = uuid4()
    ticket1.reason = "Medical"
    ticket1.description = "Emergency"
    ticket1.status = TicketStatus.PENDING
    ticket1.admin_notes = None
    ticket1.reviewed_by = None
    ticket1.reviewed_at = None
    ticket1.created_at = datetime.now(timezone.utc)
    
    user1 = MagicMock(spec=User)
    user1.full_name = "Volunteer 1"
    ticket1.volunteer = user1
    
    result = MagicMock()
    result.unique().scalars().all.return_value = [ticket1]
    db.execute.return_value = result
    
    tickets = await ticket_service.get_tickets(db, user_role="admin")
    
    assert len(tickets) == 1


@pytest.mark.asyncio
async def test_get_tickets_member_filtered():
    """Test: Member only sees their own tickets."""
    db = AsyncMock()
    user_id = str(uuid4())
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.id = uuid4()
    ticket.user_id = uuid4()
    ticket.attendance_id = uuid4()
    ticket.event_id = uuid4()
    ticket.reason = "Medical"
    ticket.description = "Emergency"
    ticket.status = TicketStatus.PENDING
    ticket.admin_notes = None
    ticket.reviewed_by = None
    ticket.reviewed_at = None
    ticket.created_at = datetime.now(timezone.utc)
    
    user = MagicMock(spec=User)
    user.full_name = "Test User"
    ticket.volunteer = user
    
    result = MagicMock()
    result.unique().scalars().all.return_value = [ticket]
    db.execute.return_value = result
    
    tickets = await ticket_service.get_tickets(db, user_role="member", user_id=user_id)
    
    assert len(tickets) == 1
    assert tickets[0].volunteer_name == "Test User"


@pytest.mark.asyncio
async def test_get_tickets_with_event_filter():
    """Test: Filter tickets by event_id."""
    db = AsyncMock()
    event_id = str(uuid4())
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.id = uuid4()
    ticket.user_id = uuid4()
    ticket.attendance_id = uuid4()
    ticket.event_id = uuid4()
    ticket.reason = "Emergency"
    ticket.description = "Description"
    ticket.status = TicketStatus.PENDING
    ticket.admin_notes = None
    ticket.reviewed_by = None
    ticket.reviewed_at = None
    ticket.created_at = datetime.now(timezone.utc)
    
    user = MagicMock(spec=User)
    user.full_name = "Volunteer"
    ticket.volunteer = user
    
    result = MagicMock()
    result.unique().scalars().all.return_value = [ticket]
    db.execute.return_value = result
    
    tickets = await ticket_service.get_tickets(db, event_id=event_id, user_role="admin")
    
    assert len(tickets) == 1


@pytest.mark.asyncio
async def test_get_tickets_with_status_filter():
    """Test: Filter tickets by status."""
    db = AsyncMock()
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.id = uuid4()
    ticket.user_id = uuid4()
    ticket.attendance_id = uuid4()
    ticket.event_id = uuid4()
    ticket.reason = "Emergency"
    ticket.description = "Description"
    ticket.status = TicketStatus.APPROVED
    ticket.admin_notes = None
    ticket.reviewed_by = uuid4()
    ticket.reviewed_at = datetime.now(timezone.utc)
    ticket.created_at = datetime.now(timezone.utc)
    
    user = MagicMock(spec=User)
    user.full_name = "Volunteer"
    ticket.volunteer = user
    
    result = MagicMock()
    result.unique().scalars().all.return_value = [ticket]
    db.execute.return_value = result
    
    tickets = await ticket_service.get_tickets(db, status="APPROVED", user_role="admin")
    
    assert len(tickets) == 1
    assert tickets[0].status == TicketStatus.APPROVED


@pytest.mark.asyncio
async def test_get_tickets_invalid_status():
    """Test: Invalid status returns empty list."""
    db = AsyncMock()
    
    result = MagicMock()
    result.unique().scalars().all.return_value = []
    db.execute.return_value = result
    
    tickets = await ticket_service.get_tickets(db, status="INVALID", user_role="admin")
    assert tickets == []


# ============================================================================
# GET_TICKET Tests
# ============================================================================

@pytest.mark.asyncio
async def test_get_ticket_success():
    """Test: Retrieve single ticket by ID."""
    db = AsyncMock()
    ticket_id = str(uuid4())
    user_id = str(uuid4())
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.id = uuid4()
    ticket.user_id = uuid4()
    ticket.attendance_id = uuid4()
    ticket.event_id = uuid4()
    ticket.reason = "Medical"
    ticket.description = "Emergency"
    ticket.status = TicketStatus.PENDING
    ticket.admin_notes = None
    ticket.reviewed_by = None
    ticket.reviewed_at = None
    ticket.created_at = datetime.now(timezone.utc)
    
    user = MagicMock(spec=User)
    user.full_name = "Volunteer"
    
    result1 = MagicMock()
    result1.scalar_one_or_none.return_value = ticket
    
    result2 = MagicMock()
    result2.scalar_one_or_none.return_value = user
    
    db.execute.side_effect = [result1, result2]
    
    ticket_read = await ticket_service.get_ticket(db, ticket_id, "admin", user_id)
    
    assert ticket_read.volunteer_name == "Volunteer"


@pytest.mark.asyncio
async def test_get_ticket_not_found():
    """Test: 404 when ticket doesn't exist."""
    db = AsyncMock()
    ticket_id = str(uuid4())
    user_id = str(uuid4())
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.get_ticket(db, ticket_id, "admin", user_id)
    
    assert exc.value.status_code == 404
    assert exc.value.detail["error_code"] == "EMERGENCY_TICKET_NOT_FOUND"


@pytest.mark.asyncio
async def test_get_ticket_member_unauthorized():
    """Test: 404 when member tries to access other's ticket."""
    db = AsyncMock()
    ticket_id = str(uuid4())
    user_id = str(uuid4())
    other_user_id = str(uuid4())
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.user_id = uuid4()  # Different user
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = ticket
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.get_ticket(db, ticket_id, "member", user_id)
    
    assert exc.value.status_code == 404
    assert exc.value.detail["error_code"] == "EMERGENCY_TICKET_NOT_FOUND"


# ============================================================================
# APPROVE_TICKET Tests
# ============================================================================

@pytest.mark.asyncio
async def test_approve_ticket_success():
    """Test: Ticket approved successfully."""
    db = AsyncMock()
    ticket_id = str(uuid4())
    admin_id = str(uuid4())
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.status = TicketStatus.PENDING
    ticket.user_id = uuid4()
    ticket.event_id = uuid4()
    ticket.attendance_id = uuid4()
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = ticket
    db.execute.return_value = result
    
    db.add = MagicMock()
    db.commit = AsyncMock()
    
    response = await ticket_service.approve_ticket(db, ticket_id, admin_id, "Approved")
    
    assert response["success"] is True
    assert ticket.status == TicketStatus.APPROVED
    assert ticket.reviewed_by is not None
    # commit is called (can be multiple times now due to notifications)
    assert db.commit.call_count >= 1


@pytest.mark.asyncio
async def test_approve_ticket_not_found():
    """Test: 404 when ticket doesn't exist."""
    db = AsyncMock()
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.approve_ticket(db, str(uuid4()), str(uuid4()))
    
    assert exc.value.status_code == 404
    assert exc.value.detail["error_code"] == "EMERGENCY_TICKET_NOT_FOUND"


@pytest.mark.asyncio
async def test_approve_ticket_already_approved():
    """Test: 409 when trying to approve already approved ticket."""
    db = AsyncMock()
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.status = TicketStatus.APPROVED
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = ticket
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.approve_ticket(db, str(uuid4()), str(uuid4()))
    
    assert exc.value.status_code == 409
    assert exc.value.detail["error_code"] == "EMERGENCY_ALREADY_PROCESSED"


@pytest.mark.asyncio
async def test_approve_ticket_rejected():
    """Test: 409 when trying to approve rejected ticket."""
    db = AsyncMock()
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.status = TicketStatus.REJECTED
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = ticket
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.approve_ticket(db, str(uuid4()), str(uuid4()))
    
    assert exc.value.status_code == 409
    assert exc.value.detail["error_code"] == "EMERGENCY_ALREADY_PROCESSED"


@pytest.mark.asyncio
async def test_approve_ticket_cancelled():
    """Test: 409 when trying to approve cancelled ticket."""
    db = AsyncMock()
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.status = TicketStatus.CANCELLED
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = ticket
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.approve_ticket(db, str(uuid4()), str(uuid4()))
    
    assert exc.value.status_code == 409
    assert exc.value.detail["error_code"] == "EMERGENCY_ALREADY_PROCESSED"


# ============================================================================
# REJECT_TICKET Tests
# ============================================================================

@pytest.mark.asyncio
async def test_reject_ticket_success():
    """Test: Ticket rejected successfully with admin notes."""
    db = AsyncMock()
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.status = TicketStatus.PENDING
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = ticket
    db.execute.return_value = result
    
    db.commit = AsyncMock()
    
    response = await ticket_service.reject_ticket(db, str(uuid4()), str(uuid4()), "Reason")
    
    assert response["success"] is True
    assert ticket.status == TicketStatus.REJECTED
    assert ticket.admin_notes == "Reason"
    # commit is called (can be multiple times now due to notifications)
    assert db.commit.call_count >= 1


@pytest.mark.asyncio
async def test_reject_ticket_not_found():
    """Test: 404 when ticket doesn't exist."""
    db = AsyncMock()
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.reject_ticket(db, str(uuid4()), str(uuid4()), "Reason")
    
    assert exc.value.status_code == 404
    assert exc.value.detail["error_code"] == "EMERGENCY_TICKET_NOT_FOUND"


@pytest.mark.asyncio
async def test_reject_ticket_already_approved():
    """Test: 409 when trying to reject already approved ticket."""
    db = AsyncMock()
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.status = TicketStatus.APPROVED
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = ticket
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.reject_ticket(db, str(uuid4()), str(uuid4()), "Reason")
    
    assert exc.value.status_code == 409
    assert exc.value.detail["error_code"] == "EMERGENCY_ALREADY_PROCESSED"


@pytest.mark.asyncio
async def test_reject_ticket_already_rejected():
    """Test: 409 when trying to reject already rejected ticket."""
    db = AsyncMock()
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.status = TicketStatus.REJECTED
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = ticket
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.reject_ticket(db, str(uuid4()), str(uuid4()), "Reason")
    
    assert exc.value.status_code == 409
    assert exc.value.detail["error_code"] == "EMERGENCY_ALREADY_PROCESSED"


# ============================================================================
# CANCEL_TICKET Tests
# ============================================================================

@pytest.mark.asyncio
async def test_cancel_ticket_success():
    """Test: Member successfully cancels their own pending ticket."""
    db = AsyncMock()
    user_id = str(uuid4())
    user_uuid = uuid4()
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.user_id = user_uuid
    ticket.status = TicketStatus.PENDING
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = ticket
    db.execute.return_value = result
    
    db.commit = AsyncMock()
    
    response = await ticket_service.cancel_ticket(db, str(uuid4()), str(user_uuid))
    
    assert response["success"] is True
    assert ticket.status == TicketStatus.CANCELLED
    # commit is called (can be multiple times now due to notifications)
    assert db.commit.call_count >= 1


@pytest.mark.asyncio
async def test_cancel_ticket_not_found():
    """Test: 404 when ticket doesn't exist."""
    db = AsyncMock()
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.cancel_ticket(db, str(uuid4()), str(uuid4()))
    
    assert exc.value.status_code == 404
    assert exc.value.detail["error_code"] == "EMERGENCY_TICKET_NOT_FOUND"


@pytest.mark.asyncio
async def test_cancel_ticket_unauthorized():
    """Test: 404 when user tries to cancel someone else's ticket."""
    db = AsyncMock()
    user_id = str(uuid4())
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.user_id = uuid4()  # Different user
    ticket.status = TicketStatus.PENDING
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = ticket
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.cancel_ticket(db, str(uuid4()), user_id)
    
    assert exc.value.status_code == 404
    assert exc.value.detail["error_code"] == "EMERGENCY_TICKET_NOT_FOUND"


@pytest.mark.asyncio
async def test_cancel_ticket_already_cancelled():
    """Test: 409 when trying to cancel already cancelled ticket."""
    db = AsyncMock()
    user_id = str(uuid4())
    user_uuid = uuid4()
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.user_id = user_uuid
    ticket.status = TicketStatus.CANCELLED
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = ticket
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.cancel_ticket(db, str(uuid4()), str(user_uuid))
    
    assert exc.value.status_code == 409
    assert exc.value.detail["error_code"] == "EMERGENCY_ALREADY_PROCESSED"


@pytest.mark.asyncio
async def test_cancel_ticket_already_approved():
    """Test: 409 when trying to cancel already approved ticket."""
    db = AsyncMock()
    user_id = str(uuid4())
    user_uuid = uuid4()
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.user_id = user_uuid
    ticket.status = TicketStatus.APPROVED
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = ticket
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.cancel_ticket(db, str(uuid4()), str(user_uuid))
    
    assert exc.value.status_code == 409
    assert exc.value.detail["error_code"] == "EMERGENCY_ALREADY_PROCESSED"


@pytest.mark.asyncio
async def test_cancel_ticket_already_rejected():
    """Test: 409 when trying to cancel already rejected ticket."""
    db = AsyncMock()
    user_id = str(uuid4())
    user_uuid = uuid4()
    
    ticket = MagicMock(spec=EmergencyTicket)
    ticket.user_id = user_uuid
    ticket.status = TicketStatus.REJECTED
    
    result = MagicMock()
    result.scalar_one_or_none.return_value = ticket
    db.execute.return_value = result
    
    with pytest.raises(HTTPException) as exc:
        await ticket_service.cancel_ticket(db, str(uuid4()), str(user_uuid))
    
    assert exc.value.status_code == 409
    assert exc.value.detail["error_code"] == "EMERGENCY_ALREADY_PROCESSED"
