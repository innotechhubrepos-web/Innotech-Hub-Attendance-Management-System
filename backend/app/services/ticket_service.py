"""
Service layer for emergency ticket operations.
Handles business logic for creating, retrieving, and processing emergency leave requests.
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from datetime import datetime
import uuid

from app.models.emergency_ticket import EmergencyTicket, TicketStatus
from app.models.attendance import AttendanceRecord
from app.models.user import User
from app.schemas.ticket import CreateTicketResponse, TicketRead


async def create_ticket(
    db: AsyncSession,
    attendance_id: str,
    reason: str,
    description: str,
    user_id: str
) -> CreateTicketResponse:
    """
    Create an emergency leave ticket.
    
    Validates:
    - Attendance exists and is ACTIVE (not checked out)
    - Attendance belongs to the requesting user
    - No existing PENDING ticket for this attendance
    
    Returns:
    - CreateTicketResponse with ticket_id and status
    
    Raises:
    - HTTPException 404 if attendance not found
    - HTTPException 422 if attendance is not active
    - HTTPException 409 if duplicate PENDING ticket exists
    - HTTPException 403 if attendance doesn't belong to user
    """
    # Validate attendance exists
    result = await db.execute(
        select(AttendanceRecord).where(AttendanceRecord.id == uuid.UUID(attendance_id))
    )
    attendance = result.scalar_one_or_none()
    
    if not attendance:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "message": "Attendance record not found.",
                "error_code": "ATTENDANCE_NOT_FOUND"
            }
        )
    
    # Validate attendance belongs to user
    if str(attendance.member_id) != user_id:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "message": "You can only create tickets for your own attendance.",
                "error_code": "UNAUTHORIZED"
            }
        )
    
    # Validate attendance is active (not checked out)
    if attendance.checked_out:
        raise HTTPException(
            status_code=422,
            detail={
                "success": False,
                "message": "Attendance record is not currently active.",
                "error_code": "ATTENDANCE_NOT_ACTIVE"
            }
        )
    
    # Check for existing PENDING ticket (unique constraint will catch this too)
    result = await db.execute(
        select(EmergencyTicket).where(
            EmergencyTicket.attendance_id == uuid.UUID(attendance_id),
            EmergencyTicket.status == TicketStatus.PENDING
        )
    )
    existing_ticket = result.scalar_one_or_none()
    
    if existing_ticket:
        raise HTTPException(
            status_code=409,
            detail={
                "success": False,
                "message": "An active emergency ticket already exists.",
                "error_code": "EMERGENCY_TICKET_EXISTS"
            }
        )
    
    # Create ticket
    ticket = EmergencyTicket(
        id=uuid.uuid4(),
        attendance_id=uuid.UUID(attendance_id),
        user_id=uuid.UUID(user_id),
        event_id=attendance.session_id,
        reason=reason,
        description=description,
        status=TicketStatus.PENDING
    )
    
    try:
        db.add(ticket)
        await db.commit()
        await db.refresh(ticket)
    except IntegrityError as e:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail={
                "success": False,
                "message": "An active emergency ticket already exists.",
                "error_code": "EMERGENCY_TICKET_EXISTS"
            }
        )
    
    # Create EMERGENCY_CREATED notification (non-blocking)
    try:
        from app.services.notification_service import NotificationService
        from app.models.notification import NotificationType
        notification_service = NotificationService(db)
        await notification_service.create_notification(
            user_id=uuid.UUID(user_id),
            notification_type=NotificationType.EMERGENCY_CREATED,
            title="Emergency Leave Request Submitted",
            message=f"Your emergency leave request has been submitted. Reason: {reason}",
            attendance_id=uuid.UUID(attendance_id)
        )
    except Exception as e:
        # Log notification creation failure but don't fail the ticket creation
        import logging
        logging.warning(f"Failed to create EMERGENCY_CREATED notification: {str(e)}")
    
    return CreateTicketResponse(
        ticket_id=str(ticket.id),
        status=ticket.status
    )


async def get_tickets(
    db: AsyncSession,
    event_id: str | None = None,
    volunteer_id: str | None = None,
    status: str | None = None,
    user_role: str = "member",
    user_id: str | None = None
) -> list[TicketRead]:
    """
    Get emergency tickets with optional filters.
    
    Filters:
    - event_id: Filter by session/event
    - volunteer_id: Filter by volunteer
    - status: Filter by ticket status
    
    Authorization:
    - Members can only see their own tickets
    - Admins can see all tickets
    
    Returns joined with User to include volunteer_name.
    """
    from sqlalchemy.orm import joinedload
    
    # Eagerly load the User relationship to avoid N+1 queries
    query = select(EmergencyTicket).join(
        User, EmergencyTicket.user_id == User.id
    ).options(joinedload(EmergencyTicket.volunteer))
    
    # Authorization: members only see their own
    if user_role == "member":
        query = query.where(EmergencyTicket.user_id == uuid.UUID(user_id))
    
    # Apply filters
    if event_id:
        query = query.where(EmergencyTicket.event_id == uuid.UUID(event_id))
    
    if volunteer_id:
        query = query.where(EmergencyTicket.user_id == uuid.UUID(volunteer_id))
    
    if status:
        try:
            status_enum = TicketStatus(status)
            query = query.where(EmergencyTicket.status == status_enum)
        except ValueError:
            # Invalid status, return empty list
            return []
    
    # Order by created_at desc (newest first)
    query = query.order_by(EmergencyTicket.created_at.desc())
    
    result = await db.execute(query)
    tickets = result.unique().scalars().all()
    
    # Build response with volunteer names - volunteer is already loaded via joinedload
    result_list = []
    for ticket in tickets:
        # Access the eagerly loaded volunteer relationship
        volunteer = ticket.volunteer
        result_list.append(TicketRead(
            id=str(ticket.id),
            attendance_id=str(ticket.attendance_id),
            user_id=str(ticket.user_id),
            event_id=str(ticket.event_id),
            volunteer_name=volunteer.full_name if volunteer else None,
            reason=ticket.reason,
            description=ticket.description,
            status=ticket.status,
            admin_notes=ticket.admin_notes,
            reviewed_by=str(ticket.reviewed_by) if ticket.reviewed_by else None,
            reviewed_at=ticket.reviewed_at,
            created_at=ticket.created_at
        ))
    
    return result_list


async def get_ticket(
    db: AsyncSession,
    ticket_id: str,
    user_role: str,
    user_id: str
) -> TicketRead:
    """
    Get a single ticket by ID.
    
    Authorization:
    - Members can only see their own tickets
    - Admins can see all tickets
    
    Returns:
    - TicketRead with all details
    
    Raises:
    - HTTPException 404 if not found or unauthorized
    """
    result = await db.execute(
        select(EmergencyTicket).where(EmergencyTicket.id == uuid.UUID(ticket_id))
    )
    ticket = result.scalar_one_or_none()
    
    if not ticket:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "message": "Emergency ticket does not exist.",
                "error_code": "EMERGENCY_TICKET_NOT_FOUND"
            }
        )
    
    # Authorization: members only see their own
    if user_role == "member" and str(ticket.user_id) != user_id:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "message": "Emergency ticket does not exist.",
                "error_code": "EMERGENCY_TICKET_NOT_FOUND"
            }
        )
    
    # Get volunteer name
    volunteer_result = await db.execute(
        select(User).where(User.id == ticket.user_id)
    )
    volunteer = volunteer_result.scalar_one_or_none()
    
    return TicketRead(
        id=str(ticket.id),
        attendance_id=str(ticket.attendance_id),
        user_id=str(ticket.user_id),
        event_id=str(ticket.event_id),
        volunteer_name=volunteer.full_name if volunteer else None,
        reason=ticket.reason,
        description=ticket.description,
        status=ticket.status,
        admin_notes=ticket.admin_notes,
        reviewed_by=str(ticket.reviewed_by) if ticket.reviewed_by else None,
        reviewed_at=ticket.reviewed_at,
        created_at=ticket.created_at
    )


async def approve_ticket(
    db: AsyncSession,
    ticket_id: str,
    admin_id: str,
    admin_notes: str | None = None
) -> dict:
    """
    Approve an emergency ticket (admin only).
    
    Validates:
    - Ticket exists
    - Ticket status is PENDING
    
    Updates:
    - status = APPROVED
    - reviewed_by = admin_id
    - reviewed_at = now()
    - admin_notes (optional)
    - Creates notification for volunteer via activity_history
    
    Returns:
    - Success response
    
    Raises:
    - HTTPException 404 if ticket not found
    - HTTPException 409 if ticket already processed
    """
    result = await db.execute(
        select(EmergencyTicket).where(EmergencyTicket.id == uuid.UUID(ticket_id))
    )
    ticket = result.scalar_one_or_none()
    
    if not ticket:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "message": "Emergency ticket does not exist.",
                "error_code": "EMERGENCY_TICKET_NOT_FOUND"
            }
        )
    
    if ticket.status != TicketStatus.PENDING:
        raise HTTPException(
            status_code=409,
            detail={
                "success": False,
                "message": "Emergency ticket has already been approved, rejected, cancelled, or used.",
                "error_code": "EMERGENCY_ALREADY_PROCESSED"
            }
        )
    
    # Update ticket
    ticket.status = TicketStatus.APPROVED
    ticket.reviewed_by = uuid.UUID(admin_id)
    ticket.reviewed_at = datetime.utcnow()
    if admin_notes:
        ticket.admin_notes = admin_notes
    
    # Create notification for volunteer using activity_history
    from app.models.activity_history import ActivityHistory, HistoryCategory, ActivityType
    
    notification_message = "Your emergency leave request has been approved."
    if admin_notes:
        notification_message += f" Admin notes: {admin_notes}"
    
    history_entry = ActivityHistory(
        id=uuid.uuid4(),
        user_id=ticket.user_id,  # Volunteer who created the ticket
        event_id=ticket.event_id,
        attendance_id=ticket.attendance_id,
        category=HistoryCategory.NOTIFICATION,
        activity_type=ActivityType.EMERGENCY_APPROVED,
        title="Emergency Leave Approved",
        description=notification_message,
        extra_data={
            "ticket_id": str(ticket.id),
            "reviewed_by": str(admin_id),
            "reviewed_at": ticket.reviewed_at.isoformat()
        }
    )
    db.add(history_entry)
    
    await db.commit()
    
    # Create EMERGENCY_APPROVED notification (non-blocking)
    try:
        from app.services.notification_service import NotificationService
        from app.models.notification import NotificationType
        notification_service = NotificationService(db)
        await notification_service.create_notification(
            user_id=ticket.user_id,
            notification_type=NotificationType.EMERGENCY_APPROVED,
            title="Emergency Leave Approved",
            message="Your emergency leave request has been approved.",
            attendance_id=ticket.attendance_id
        )
    except Exception as e:
        # Log notification creation failure but don't fail the approval
        import logging
        logging.warning(f"Failed to create EMERGENCY_APPROVED notification: {str(e)}")
    
    return {
        "success": True,
        "message": "Emergency ticket approved successfully.",
        "data": None
    }


async def reject_ticket(
    db: AsyncSession,
    ticket_id: str,
    admin_id: str,
    admin_notes: str
) -> dict:
    """
    Reject an emergency ticket (admin only).
    
    Validates:
    - Ticket exists
    - Ticket status is PENDING
    - admin_notes is provided (required)
    
    Updates:
    - status = REJECTED
    - reviewed_by = admin_id
    - reviewed_at = now()
    - admin_notes (required)
    
    Returns:
    - Success response
    
    Raises:
    - HTTPException 404 if ticket not found
    - HTTPException 409 if ticket already processed
    """
    result = await db.execute(
        select(EmergencyTicket).where(EmergencyTicket.id == uuid.UUID(ticket_id))
    )
    ticket = result.scalar_one_or_none()
    
    if not ticket:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "message": "Emergency ticket does not exist.",
                "error_code": "EMERGENCY_TICKET_NOT_FOUND"
            }
        )
    
    if ticket.status != TicketStatus.PENDING:
        raise HTTPException(
            status_code=409,
            detail={
                "success": False,
                "message": "Emergency ticket has already been approved, rejected, cancelled, or used.",
                "error_code": "EMERGENCY_ALREADY_PROCESSED"
            }
        )
    
    # Update ticket
    ticket.status = TicketStatus.REJECTED
    ticket.reviewed_by = uuid.UUID(admin_id)
    ticket.reviewed_at = datetime.utcnow()
    ticket.admin_notes = admin_notes
    
    await db.commit()
    
    # Create EMERGENCY_REJECTED notification (non-blocking)
    try:
        from app.services.notification_service import NotificationService
        from app.models.notification import NotificationType
        notification_service = NotificationService(db)
        await notification_service.create_notification(
            user_id=ticket.user_id,
            notification_type=NotificationType.EMERGENCY_REJECTED,
            title="Emergency Leave Rejected",
            message=f"Your emergency leave request has been rejected. Reason: {admin_notes}",
            attendance_id=ticket.attendance_id
        )
    except Exception as e:
        # Log notification creation failure but don't fail the rejection
        import logging
        logging.warning(f"Failed to create EMERGENCY_REJECTED notification: {str(e)}")
    
    return {
        "success": True,
        "message": "Emergency ticket rejected successfully.",
        "data": None
    }


async def cancel_ticket(
    db: AsyncSession,
    ticket_id: str,
    user_id: str
) -> dict:
    """
    Cancel an emergency ticket (member only, own tickets).
    
    Validates:
    - Ticket exists
    - Ticket belongs to user
    - Ticket status is PENDING
    
    Updates:
    - status = CANCELLED
    
    Returns:
    - Success response
    
    Raises:
    - HTTPException 404 if ticket not found or doesn't belong to user
    - HTTPException 409 if ticket already processed
    """
    result = await db.execute(
        select(EmergencyTicket).where(EmergencyTicket.id == uuid.UUID(ticket_id))
    )
    ticket = result.scalar_one_or_none()
    
    if not ticket:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "message": "Emergency ticket does not exist.",
                "error_code": "EMERGENCY_TICKET_NOT_FOUND"
            }
        )
    
    # Verify ownership
    if str(ticket.user_id) != user_id:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "message": "Emergency ticket does not exist.",
                "error_code": "EMERGENCY_TICKET_NOT_FOUND"
            }
        )
    
    if ticket.status != TicketStatus.PENDING:
        raise HTTPException(
            status_code=409,
            detail={
                "success": False,
                "message": "Emergency ticket has already been approved, rejected, cancelled, or used.",
                "error_code": "EMERGENCY_ALREADY_PROCESSED"
            }
        )
    
    # Update ticket
    ticket.status = TicketStatus.CANCELLED
    
    await db.commit()
    
    # Create EMERGENCY_CANCELLED notification (non-blocking)
    try:
        from app.services.notification_service import NotificationService
        from app.models.notification import NotificationType
        notification_service = NotificationService(db)
        await notification_service.create_notification(
            user_id=ticket.user_id,
            notification_type=NotificationType.EMERGENCY_CANCELLED,
            title="Emergency Leave Cancelled",
            message="Your emergency leave request has been cancelled.",
            attendance_id=ticket.attendance_id
        )
    except Exception as e:
        # Log notification creation failure but don't fail the cancellation
        import logging
        logging.warning(f"Failed to create EMERGENCY_CANCELLED notification: {str(e)}")
    
    return {
        "success": True,
        "message": "Emergency ticket cancelled successfully.",
        "data": None
    }
