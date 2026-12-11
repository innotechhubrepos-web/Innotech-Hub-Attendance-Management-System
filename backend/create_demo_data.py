"""
Demo Data Generation Script for Phase 2

Creates realistic test scenarios with:
- Multiple sessions with different boundary types
- Members with various attendance patterns
- Presence events showing leave/return behavior
- Complete check-in through check-out lifecycles

Run this to populate the database with demo data for testing/demonstration.
"""

import asyncio
from datetime import datetime, timedelta
from uuid import UUID
import random

from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.models.session import Session, SessionStatus, BoundaryType
from app.models.attendance import AttendanceRecord, AttendanceStatus
from app.models.presence_event import PresenceEvent, PresenceEventType, PresenceStatus


# Demo users
DEMO_USERS = [
    {"name": "Alice Johnson", "email": "alice@demo.com", "role": UserRole.MEMBER},
    {"name": "Bob Smith", "email": "bob@demo.com", "role": UserRole.MEMBER},
    {"name": "Charlie Brown", "email": "charlie@demo.com", "role": UserRole.MEMBER},
    {"name": "Diana Prince", "email": "diana@demo.com", "role": UserRole.MEMBER},
    {"name": "Eve Martinez", "email": "eve@demo.com", "role": UserRole.MEMBER},
]

# Demo boundary (InnoTech Hub example - simple square)
DEMO_BOUNDARY = {
    "type": "Polygon",
    "coordinates": [[
        [78.486571, 17.385144],  # NW
        [78.486771, 17.385144],  # NE
        [78.486771, 17.384944],  # SE
        [78.486571, 17.384944],  # SW
        [78.486571, 17.385144]   # Close
    ]]
}

# Coordinates
CENTER = (17.385044, 78.486671)
INSIDE = (17.385044, 78.486671)
OUTSIDE = (17.390000, 78.490000)


async def create_demo_users(db: AsyncSession, admin_id: UUID):
    """Create demo member users."""
    print("Creating demo users...")
    users = []
    
    for user_data in DEMO_USERS:
        user = User(
            full_name=user_data["name"],
            email=user_data["email"],
            password_hash=hash_password("demo123"),
            role=user_data["role"]
        )
        db.add(user)
        users.append(user)
    
    await db.commit()
    print(f"✅ Created {len(users)} demo users")
    return users


async def create_demo_session(
    db: AsyncSession,
    admin_id: UUID,
    title: str,
    days_ago: int = 0
) -> Session:
    """Create a demo session."""
    session_date = datetime.now() - timedelta(days=days_ago)
    
    session = Session(
        title=title,
        purpose="Demo session for testing Phase 2 features",
        date=session_date.date(),
        start_time=session_date.replace(hour=9, minute=0, second=0, microsecond=0),
        end_time=session_date.replace(hour=11, minute=0, second=0, microsecond=0),
        grace_period_minutes=10,
        boundary_type=BoundaryType.GEOJSON,
        geojson=DEMO_BOUNDARY,
        captured_points=None,
        gps_update_interval=15,
        outside_grace_period=15,
        auto_timeout_minutes=30,
        status=SessionStatus.CLOSED if days_ago > 0 else SessionStatus.OPEN,
        created_by=admin_id
    )
    
    db.add(session)
    await db.commit()
    await db.refresh(session)
    
    print(f"✅ Created session: {title}")
    return session


async def create_attendance_with_events(
    db: AsyncSession,
    session: Session,
    member: User,
    scenario: str
):
    """
    Create attendance record with realistic presence events.
    
    Scenarios:
    - "perfect": Check-in, stay inside, check-out
    - "one_leave": Check-in, leave once, return, check-out
    - "multiple_leaves": Check-in, leave multiple times, check-out
    - "no_checkout": Check-in, some updates, no check-out
    """
    
    base_time = session.start_time + timedelta(minutes=random.randint(0, 10))
    
    # Check-in
    attendance = AttendanceRecord(
        session_id=session.id,
        member_id=member.id,
        check_in_time=base_time,
        latitude=INSIDE[0],
        longitude=INSIDE[1],
        gps_accuracy_meters=random.uniform(5, 15),
        photo_path=f"media/{session.id}_{member.id}.jpg",
        final_status=AttendanceStatus.PRESENT
    )
    db.add(attendance)
    await db.flush()
    
    # CHECK_IN event
    check_in_event = PresenceEvent(
        attendance_id=attendance.id,
        event_type=PresenceEventType.CHECK_IN,
        latitude=INSIDE[0],
        longitude=INSIDE[1],
        accuracy=random.uniform(5, 15),
        provider="gps",
        recorded_at=base_time,
        inside_boundary=True,
        status=PresenceStatus.ACTIVE
    )
    db.add(check_in_event)
    
    current_time = base_time + timedelta(minutes=5)
    
    if scenario == "perfect":
        # Stay inside, regular updates
        for i in range(3):
            event = PresenceEvent(
                attendance_id=attendance.id,
                event_type=PresenceEventType.LOCATION_UPDATE,
                latitude=INSIDE[0] + random.uniform(-0.0001, 0.0001),
                longitude=INSIDE[1] + random.uniform(-0.0001, 0.0001),
                accuracy=random.uniform(5, 15),
                provider="gps",
                recorded_at=current_time,
                inside_boundary=True,
                status=PresenceStatus.ACTIVE
            )
            db.add(event)
            current_time += timedelta(minutes=15)
        
        # Check-out
        attendance.check_out_time = current_time
        attendance.attendance_duration_minutes = int((current_time - base_time).total_seconds() / 60)
        attendance.outside_duration_minutes = 0
        attendance.checked_out = True
        
        checkout_event = PresenceEvent(
            attendance_id=attendance.id,
            event_type=PresenceEventType.CHECK_OUT,
            latitude=INSIDE[0],
            longitude=INSIDE[1],
            accuracy=random.uniform(5, 15),
            provider="gps",
            recorded_at=current_time,
            inside_boundary=True,
            status=PresenceStatus.ACTIVE
        )
        db.add(checkout_event)
    
    elif scenario == "one_leave":
        # Inside for a bit
        event = PresenceEvent(
            attendance_id=attendance.id,
            event_type=PresenceEventType.LOCATION_UPDATE,
            latitude=INSIDE[0],
            longitude=INSIDE[1],
            accuracy=random.uniform(5, 15),
            provider="gps",
            recorded_at=current_time,
            inside_boundary=True,
            status=PresenceStatus.ACTIVE
        )
        db.add(event)
        current_time += timedelta(minutes=15)
        
        # Leave
        leave_time = current_time
        left_event = PresenceEvent(
            attendance_id=attendance.id,
            event_type=PresenceEventType.LEFT,
            latitude=OUTSIDE[0],
            longitude=OUTSIDE[1],
            accuracy=random.uniform(5, 15),
            provider="gps",
            recorded_at=current_time,
            inside_boundary=False,
            status=PresenceStatus.LEFT
        )
        db.add(left_event)
        current_time += timedelta(minutes=10)  # Outside for 10 min
        
        # Return
        returned_event = PresenceEvent(
            attendance_id=attendance.id,
            event_type=PresenceEventType.RETURNED,
            latitude=INSIDE[0],
            longitude=INSIDE[1],
            accuracy=random.uniform(5, 15),
            provider="gps",
            recorded_at=current_time,
            inside_boundary=True,
            status=PresenceStatus.ACTIVE
        )
        db.add(returned_event)
        current_time += timedelta(minutes=20)
        
        # Check-out
        attendance.check_out_time = current_time
        total_minutes = int((current_time - base_time).total_seconds() / 60)
        outside_minutes = 10
        attendance.attendance_duration_minutes = total_minutes
        attendance.outside_duration_minutes = outside_minutes
        attendance.checked_out = True
        
        checkout_event = PresenceEvent(
            attendance_id=attendance.id,
            event_type=PresenceEventType.CHECK_OUT,
            latitude=INSIDE[0],
            longitude=INSIDE[1],
            accuracy=random.uniform(5, 15),
            provider="gps",
            recorded_at=current_time,
            inside_boundary=True,
            status=PresenceStatus.ACTIVE
        )
        db.add(checkout_event)
    
    elif scenario == "no_checkout":
        # Just a few updates, no check-out
        for i in range(2):
            event = PresenceEvent(
                attendance_id=attendance.id,
                event_type=PresenceEventType.LOCATION_UPDATE,
                latitude=INSIDE[0] + random.uniform(-0.0001, 0.0001),
                longitude=INSIDE[1] + random.uniform(-0.0001, 0.0001),
                accuracy=random.uniform(5, 15),
                provider="gps",
                recorded_at=current_time,
                inside_boundary=True,
                status=PresenceStatus.ACTIVE
            )
            db.add(event)
            current_time += timedelta(minutes=15)
    
    await db.commit()


async def generate_demo_data():
    """Main function to generate all demo data."""
    print("\n" + "="*60)
    print("Generating Phase 2 Demo Data")
    print("="*60 + "\n")
    
    # Get database session
    async for db in get_db():
        # Get admin user
        from sqlalchemy import select
        result = await db.execute(
            select(User).where(User.email == "admin@innotech.com")
        )
        admin = result.scalar_one_or_none()
        
        if not admin:
            print("❌ Admin user not found. Run seed_db.py first.")
            return
        
        print(f"Using admin: {admin.full_name} ({admin.email})")
        
        # Create demo users
        demo_users = await create_demo_users(db, admin.id)
        
        # Create demo sessions
        print("\nCreating demo sessions...")
        
        session1 = await create_demo_session(
            db, admin.id,
            "Morning Workshop - Perfect Attendance",
            days_ago=2
        )
        
        session2 = await create_demo_session(
            db, admin.id,
            "Afternoon Session - Mixed Attendance",
            days_ago=1
        )
        
        session3 = await create_demo_session(
            db, admin.id,
            "Live Session - Currently Active",
            days_ago=0
        )
        
        # Generate attendance for session 1 (all perfect)
        print("\nGenerating attendance for Session 1...")
        for user in demo_users[:3]:
            await create_attendance_with_events(db, session1, user, "perfect")
        
        # Generate attendance for session 2 (mixed)
        print("Generating attendance for Session 2...")
        await create_attendance_with_events(db, session2, demo_users[0], "perfect")
        await create_attendance_with_events(db, session2, demo_users[1], "one_leave")
        await create_attendance_with_events(db, session2, demo_users[2], "one_leave")
        await create_attendance_with_events(db, session2, demo_users[3], "perfect")
        
        # Generate attendance for session 3 (some active, some checked out)
        print("Generating attendance for Session 3...")
        await create_attendance_with_events(db, session3, demo_users[0], "perfect")
        await create_attendance_with_events(db, session3, demo_users[1], "one_leave")
        await create_attendance_with_events(db, session3, demo_users[2], "no_checkout")
        await create_attendance_with_events(db, session3, demo_users[3], "no_checkout")
        await create_attendance_with_events(db, session3, demo_users[4], "no_checkout")
        
        print("\n" + "="*60)
        print("✅ Demo Data Generation Complete!")
        print("="*60)
        print("\nDemo Accounts Created:")
        print("  Admin: admin@innotech.com / admin123")
        for user in DEMO_USERS:
            print(f"  {user['name']}: {user['email']} / demo123")
        
        print("\nDemo Sessions Created:")
        print(f"  1. {session1.title} (ID: {session1.id})")
        print(f"  2. {session2.title} (ID: {session2.id})")
        print(f"  3. {session3.title} (ID: {session3.id})")
        
        print("\nYou can now:")
        print("  - Login with any demo account")
        print("  - Test all Phase 2 features")
        print("  - View live status for Session 3")
        print("  - Generate reports for any session")
        print("\n" + "="*60 + "\n")
        
        break  # Exit after first db session


if __name__ == "__main__":
    asyncio.run(generate_demo_data())
