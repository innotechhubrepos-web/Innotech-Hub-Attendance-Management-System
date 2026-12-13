"""Sessions service - CRUD operations with boundary validation and M21 audit logging."""

from uuid import UUID
from typing import List, Optional
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, update
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status

from app.models.session import Session, SessionStatus
from app.models.attendance import AttendanceRecord, AttendanceStatus
from app.models.volunteer_block import VolunteerBlock, BlockStatus
from app.models.user import User
from app.schemas.session import SessionCreate
from app.services import boundary_service


def compute_session_status(session: Session) -> SessionStatus:
    """
    Compute the current status of a session based on current time.
    
    Args:
        session: Session object
        
    Returns:
        Computed status (SCHEDULED, OPEN, or CLOSED)
    """
    # Normalize session times (SQLite strips timezone info on retrieval)
    # Must be done BEFORE timezone check for comparison consistency
    if session.start_time and session.start_time.tzinfo is None:
        session.start_time = session.start_time.replace(tzinfo=timezone.utc)
    if session.end_time and session.end_time.tzinfo is None:
        session.end_time = session.end_time.replace(tzinfo=timezone.utc)
    
    # Now compare using timezone-aware datetime
    now = datetime.now(timezone.utc)
    
    # If manually closed, respect that
    if session.status == SessionStatus.CLOSED:
        return SessionStatus.CLOSED
    
    # Compute based on time
    if now < session.start_time:
        return SessionStatus.SCHEDULED
    elif now >= session.start_time and now < session.end_time:
        return SessionStatus.OPEN
    else:
        return SessionStatus.CLOSED


async def create_session(data: SessionCreate, admin_id: UUID, db: AsyncSession) -> Session:
    """
    Create a new session with boundary validation and M21 audit logging.
    
    Args:
        data: Session creation data
        admin_id: Admin user ID
        db: Database session
        
    Returns:
        Created session
    """
    # Validate and convert boundary
    # Note: data.boundary is already a dict or list (not a Pydantic model) when Union[Dict, List] is used
    if data.boundary_type == "GEOJSON":
        # Validate GeoJSON - data.boundary is already a dict
        geojson = data.boundary
        boundary_service.validate_geojson(geojson)
        captured_points = None
    elif data.boundary_type == "CAPTURED_POINTS":
        # Validate captured points - data.boundary is already a list
        points = data.boundary
        boundary_service.validate_captured_points(points)
        # Convert to GeoJSON for storage
        geojson = boundary_service.convert_captured_points_to_geojson(points)
        captured_points = points
    else:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "INVALID_BOUNDARY_TYPE",
                "message": "boundary_type must be GEOJSON or CAPTURED_POINTS"
            }
        )
    
    # Create session
    session = Session(
        title=data.title,
        purpose=data.purpose,
        date=data.date,
        start_time=data.start_time,
        end_time=data.end_time,
        grace_period_minutes=data.grace_period_minutes,
        boundary_type=data.boundary_type,
        geojson=geojson,
        captured_points=captured_points,
        gps_update_interval=data.gps_update_interval,
        outside_grace_period=data.outside_grace_period,
        auto_timeout_minutes=data.auto_timeout_minutes,
        created_by=admin_id,
        status=SessionStatus.SCHEDULED
    )
    
    db.add(session)
    await db.flush()
    
    # M21: Audit session creation
    from app.services.audit_log_service import record_event
    from app.models.activity_history import HistoryCategory, ActivityType
    
    try:
        await record_event(
            db=db,
            user_id=admin_id,
            event_id=session.id,
            category=HistoryCategory.ADMIN,
            activity_type=ActivityType.SESSION_JOINED,  # Using closest available type
            title="Session Created",
            description=f"Admin created session '{session.title}'",
            extra_data={
                "session_id": str(session.id),
                "title": session.title,
                "date": session.date.isoformat(),
                "start_time": session.start_time.isoformat(),
                "end_time": session.end_time.isoformat(),
                "status": session.status.value
            },
            new_values={
                "title": session.title,
                "purpose": session.purpose,
                "status": session.status.value
            },
            actor_id=admin_id,
            retention_days=730  # Longer retention for session management
        )
    except Exception:
        # Don't let audit failure prevent session creation
        pass
    
    await db.commit()
    await db.refresh(session)
    
    return session


async def get_sessions(user: User, db: AsyncSession) -> List[Session]:
    """
    Get sessions based on user role with computed status.
    
    READ-ONLY operation: Does not modify database state.
    
    Args:
        user: Current user
        db: Database session
        
    Returns:
        List of sessions with computed status
    """
    if user.role.value == "admin":
        # Admin sees all their sessions
        result = await db.execute(
            select(Session).where(Session.created_by == user.id).order_by(Session.created_at.desc())
        )
        sessions = result.scalars().all()
    else:
        # Member sees all sessions (we'll filter by computed status below)
        result = await db.execute(
            select(Session).order_by(Session.start_time)
        )
        sessions = result.scalars().all()
    
    # Compute session status based on current time and return appropriate sessions
    # NOTE: Status is computed but NOT persisted. This is a read-only operation.
    sessions_to_return = []
    for session in sessions:
        computed_status = compute_session_status(session)
        
        # For members, only include OPEN sessions
        if user.role.value == "admin":
            sessions_to_return.append(session)
        elif computed_status == SessionStatus.OPEN:
            sessions_to_return.append(session)
    
    return sessions_to_return


async def get_session(session_id: UUID, user: User, db: AsyncSession) -> Session:
    """
    Get session detail with computed status and eagerly loaded attendance records.
    
    Args:
        session_id: Session ID
        user: Current user
        db: Database session
        
    Returns:
        Session with attendance records and member details
    """
    result = await db.execute(
        select(Session)
        .where(Session.id == session_id)
        .options(
            selectinload(Session.attendance_records).selectinload(AttendanceRecord.member)
        )
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Session not found"}
        )
    
    # Admin must own the session
    if user.role.value == "admin" and session.created_by != user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Session not found or not owned by this admin"}
        )
    
    # Compute and update status
    computed_status = compute_session_status(session)
    if session.status != computed_status:
        session.status = computed_status
        await db.commit()
        await db.refresh(session)
    
    return session


async def process_session_closure(session_id: UUID, db: AsyncSession) -> bool:
    """
    Process block counter decrements for a closed session with atomic exactly-once semantics.
    
    This function:
    1. Atomically marks session as processed via UPDATE with RETURNING (database-level lock)
    2. Only proceeds if exactly one row is updated (won the concurrency race)
    3. Decrements block counters for eligible attendees (PRESENT, LATE, PENDING_VERIFICATION)
    4. Records audit events for each decrement
    5. Rolls back entire transaction if audit recording fails
    
    Eligible attendees are those with:
    - final_status = PRESENT, LATE, or PENDING_VERIFICATION
    - ACTIVE volunteer block
    - REMOVED blocks are never decremented (implicit via get_user_active_block())
    
    Args:
        session_id: Session ID to process
        db: Database session
        
    Returns:
        True if blocks were processed, False if session was already processed, not closed, or not found
        
    Raises:
        HTTPException: If audit recording fails (transaction will rollback)
    """
    # ATOMIC STEP 1: Conditional UPDATE with RETURNING
    # Only mark as processed if status=CLOSED and blocks_processed_at IS NULL
    # This is atomic at the database level: PostgreSQL locks the row and only one transaction succeeds
    update_stmt = (
        update(Session)
        .where(
            and_(
                Session.id == session_id,
                Session.status == SessionStatus.CLOSED,
                Session.blocks_processed_at.is_(None)
            )
        )
        .values({Session.blocks_processed_at: datetime.now(timezone.utc)})
        .returning(Session.id)
    )
    
    result = await db.execute(update_stmt)
    updated_rows = result.fetchall()
    
    # Only proceed if exactly one row was updated (atomic success)
    if not updated_rows:
        # Session not found, not closed, or already processed by another transaction
        return False
    
    # STEP 2: Retrieve updated session to get attendee records
    result = await db.execute(
        select(Session).where(Session.id == session_id)
    )
    session = result.scalar_one()
    
    # STEP 3: Get eligible attendees for this session
    # Eligible: PRESENT, LATE, or PENDING_VERIFICATION
    result = await db.execute(
        select(AttendanceRecord).where(
            and_(
                AttendanceRecord.session_id == session_id,
                AttendanceRecord.final_status.in_([
                    AttendanceStatus.PRESENT,
                    AttendanceStatus.LATE,
                    AttendanceStatus.PENDING_VERIFICATION
                ])
            )
        )
    )
    eligible_attendees = result.scalars().all()
    
    # STEP 4: For each eligible attendee, check if they have an ACTIVE block and decrement
    from app.services.block_service import BlockService
    from app.services.audit_log_service import record_event
    from app.models.activity_history import HistoryCategory, ActivityType
    
    block_service = BlockService(db)
    decremented_blocks_count = 0
    
    for attendee in eligible_attendees:
        # Get ACTIVE block for this volunteer (never returns REMOVED blocks)
        active_block = await block_service.get_user_active_block(attendee.member_id)
        
        if active_block:
            # Decrement counter
            old_remaining = active_block.blocked_events_remaining
            active_block.blocked_events_remaining -= 1
            decremented_blocks_count += 1
            
            # Check if completion threshold reached
            if active_block.blocked_events_remaining <= 0:
                active_block.status = BlockStatus.COMPLETED
                active_block.completed_at = datetime.now(timezone.utc)
            
            await db.flush()
            
            # Record audit event for block decrement
            # This may fail, triggering transaction rollback
            try:
                await record_event(
                    db=db,
                    user_id=attendee.member_id,
                    event_id=session_id,
                    category=HistoryCategory.ADMIN,
                    activity_type=ActivityType.SESSION_COMPLETED,
                    title="Block Counter Decremented",
                    description=f"Block counter decremented due to session completion. Remaining: {active_block.blocked_events_remaining}",
                    extra_data={
                        "session_id": str(session_id),
                        "block_id": str(active_block.id),
                        "previous_remaining": old_remaining,
                        "new_remaining": active_block.blocked_events_remaining,
                        "new_status": active_block.status.value
                    },
                    actor_id=None,  # System-initiated
                    retention_days=730
                )
            except Exception as e:
                # Audit recording failure rolls back entire transaction (including blocks_processed_at)
                await db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail={
                        "code": "AUDIT_RECORDING_FAILED",
                        "message": "Failed to record audit event for block decrement. Transaction rolled back."
                    }
                )
    
    # STEP 5: Record session closure event (may also fail with rollback)
    try:
        await record_event(
            db=db,
            user_id=session.created_by,
            event_id=session_id,
            category=HistoryCategory.ADMIN,
            activity_type=ActivityType.SESSION_COMPLETED,
            title="Session Blocks Processed",
            description=f"Block counter decrements processed for {len(eligible_attendees)} attendee(s), {decremented_blocks_count} block(s) decremented",
            extra_data={
                "session_id": str(session_id),
                "eligible_attendees_count": len(eligible_attendees),
                "blocks_decremented_count": decremented_blocks_count
            },
            actor_id=None,
            retention_days=730
        )
    except Exception as e:
        # Audit recording failure rolls back entire transaction (including blocks_processed_at)
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "AUDIT_RECORDING_FAILED",
                "message": "Failed to record session closure audit event. Transaction rolled back."
            }
        )
    
    # STEP 6: Commit entire transaction atomically
    # Conditional UPDATE is now committed along with block decrements and audit records
    await db.commit()
    
    return True


async def close_session(session_id: UUID, admin_id: UUID, db: AsyncSession) -> Session:
    """
    Manually close a session with M21 audit logging.
    
    Args:
        session_id: Session ID
        admin_id: Admin user ID
        db: Database session
        
    Returns:
        Updated session
    """
    result = await db.execute(
        select(Session).where(Session.id == session_id, Session.created_by == admin_id)
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Session not found or not owned by this admin"}
        )
    
    if session.status == SessionStatus.CLOSED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "ALREADY_CLOSED", "message": "Session is already closed"}
        )
    
    # Capture previous status
    previous_status = session.status.value
    
    session.status = SessionStatus.CLOSED
    await db.flush()
    
    # M21: Audit session closure
    from app.services.audit_log_service import record_event
    from app.models.activity_history import HistoryCategory, ActivityType
    
    try:
        await record_event(
            db=db,
            user_id=admin_id,
            event_id=session_id,
            category=HistoryCategory.ADMIN,
            activity_type=ActivityType.SESSION_COMPLETED,
            title="Session Manually Closed",
            description=f"Admin manually closed session '{session.title}'",
            extra_data={
                "session_id": str(session_id),
                "title": session.title,
                "manual_closure": True
            },
            previous_values={"status": previous_status},
            new_values={"status": session.status.value},
            actor_id=admin_id,
            retention_days=730
        )
    except Exception:
        pass
    
    await db.commit()
    
    # Process block decrements atomically after session is closed
    # This may raise HTTPException with 500 error if audit recording fails
    try:
        await process_session_closure(session_id, db)
    except HTTPException:
        # Re-raise with explicit context
        raise
    except Exception as e:
        # Unexpected error
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "SESSION_CLOSURE_PROCESSING_FAILED",
                "message": f"Failed to process block decrements: {str(e)}"
            }
        )
    
    await db.refresh(session)
    
    return session
