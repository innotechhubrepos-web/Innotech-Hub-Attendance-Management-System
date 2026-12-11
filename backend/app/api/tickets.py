"""Emergency Tickets API routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_admin, get_current_user
from app.core.database import get_db
from app.schemas.ticket import (
    CreateTicketRequest,
    CreateTicketResponse,
    TicketRead,
    ApproveTicketRequest,
    RejectTicketRequest
)
from app.services import ticket_service

router = APIRouter()


@router.get("")
async def list_tickets(
    status: str | None = None,
    event_id: str | None = None,
    volunteer_id: str | None = None,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List emergency tickets with optional filters.
    
    Query Parameters:
    - status: Filter by ticket status (PENDING, APPROVED, REJECTED, etc.)
    - event_id: Filter by session/event UUID
    - volunteer_id: Filter by volunteer UUID
    
    Authorization:
    - Members can only see their own tickets
    - Admins can see all tickets
    
    Per API Contract: GET /tickets
    """
    tickets = await ticket_service.get_tickets(
        db=db,
        event_id=event_id,
        volunteer_id=volunteer_id,
        status=status,
        user_role=current_user.role,
        user_id=str(current_user.id)
    )
    
    return {
        "success": True,
        "message": "Tickets retrieved successfully.",
        "data": tickets
    }


@router.get("/{ticket_id}")
async def get_ticket(
    ticket_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a single emergency ticket by ID.
    
    Authorization:
    - Members can only see their own tickets
    - Admins can see all tickets
    
    Per API Contract: GET /tickets/{id}
    """
    ticket = await ticket_service.get_ticket(
        db=db,
        ticket_id=ticket_id,
        user_role=current_user.role,
        user_id=str(current_user.id)
    )
    
    return {
        "success": True,
        "message": "Ticket retrieved successfully.",
        "data": ticket
    }


@router.post("", status_code=201)
async def create_ticket(
    request: CreateTicketRequest,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create an emergency leave request.
    
    Request Body:
    - attendance_id: UUID of active attendance record
    - reason: Brief reason (max 255 chars)
    - description: Detailed explanation (max 100 chars)
    
    Validates:
    - Attendance exists and is active
    - Attendance belongs to requesting member
    - No existing PENDING ticket for this attendance
    
    Per API Contract: POST /tickets
    """
    # ISSUE #1 FIX: current_user is User object, access .id directly
    response = await ticket_service.create_ticket(
        db=db,
        attendance_id=request.attendance_id,
        reason=request.reason,
        description=request.description,
        user_id=str(current_user.id)
    )
    
    return {
        "success": True,
        "message": "Emergency ticket created successfully.",
        "data": response
    }


@router.post("/{ticket_id}/approve")
async def approve_ticket(
    ticket_id: str,
    request: ApproveTicketRequest | None = None,
    current_user=Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Approve an emergency leave request (admin only).
    
    Optional Request Body:
    - admin_notes: Optional notes from admin
    
    Validates:
    - Ticket exists
    - Ticket status is PENDING
    
    Per API Contract: POST /tickets/{id}/approve
    """
    admin_notes = request.admin_notes if request else None
    
    # ISSUE #1 FIX: current_user is User object, access .id directly
    result = await ticket_service.approve_ticket(
        db=db,
        ticket_id=ticket_id,
        admin_id=str(current_user.id),
        admin_notes=admin_notes
    )
    
    return result


@router.post("/{ticket_id}/reject")
async def reject_ticket(
    ticket_id: str,
    request: RejectTicketRequest,
    current_user=Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Reject an emergency leave request (admin only).
    
    Request Body:
    - admin_notes: Required reason for rejection
    
    Validates:
    - Ticket exists
    - Ticket status is PENDING
    - admin_notes is provided
    
    Per API Contract: POST /tickets/{id}/reject
    """
    # ISSUE #1 FIX: current_user is User object, access .id directly
    result = await ticket_service.reject_ticket(
        db=db,
        ticket_id=ticket_id,
        admin_id=str(current_user.id),
        admin_notes=request.admin_notes
    )
    
    return result


@router.post("/{ticket_id}/cancel")
async def cancel_ticket(
    ticket_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Cancel a pending emergency leave request (member only).
    
    Validates:
    - Ticket exists
    - Ticket belongs to requesting member
    - Ticket status is PENDING
    
    Per API Contract: POST /tickets/{id}/cancel
    """
    # ISSUE #1 FIX: current_user is User object, access .id directly
    result = await ticket_service.cancel_ticket(
        db=db,
        ticket_id=ticket_id,
        user_id=str(current_user.id)
    )
    
    return result
