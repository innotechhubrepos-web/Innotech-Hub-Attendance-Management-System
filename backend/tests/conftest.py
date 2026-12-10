"""Shared test fixtures for backend tests."""

import os
import pytest
from uuid import uuid4
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.dialects.sqlite.base import SQLiteTypeCompiler
from sqlalchemy import text
from dotenv import load_dotenv
from app.core.database import Base
from app.core.security import hash_password
from app.models.user import User
from app.models.session import Session, SessionStatus, BoundaryType


# Load environment variables from .env file
load_dotenv()


# Allow SQLite test DB to compile PostgreSQL-specific column types.
SQLiteTypeCompiler.visit_JSONB = lambda self, type_, **kw: self.visit_JSON(type_, **kw)


TEST_BOUNDARY = {
    "type": "Polygon",
    "coordinates": [[
        [78.486571, 17.385144],
        [78.486771, 17.385144],
        [78.486771, 17.384944],
        [78.486571, 17.384944],
        [78.486571, 17.385144],
    ]],
}


# Determine if we should use PostgreSQL for tests
USE_POSTGRESQL = os.getenv("TEST_USE_POSTGRESQL", "false").lower() == "true"
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")


# PostgreSQL ENUM types to copy to test schema
POSTGRESQL_ENUM_TYPES = [
    "user_role",
    "session_status",
    "boundary_type",
    "review_decision",
    "presence_event_type",
    "presence_status",
    "evidence_type",
    "ticket_status",
    "backup_status",
    "attendance_status",
    "history_category",
    "activity_type",
    "assignment_status",
    "assignment_source",
    "activity_status",
    "activity_priority"
]


@pytest.fixture(scope="function")
async def test_db():
    """Create test database (PostgreSQL or SQLite depending on TEST_USE_POSTGRESQL env var)."""
    if USE_POSTGRESQL:
        # Use PostgreSQL with async connection
        # Convert postgresql:// to postgresql+asyncpg://
        async_db_url = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
        
        # Create a unique test schema for this test
        test_schema = f"test_{uuid4().hex[:8]}"
        
        # Create engine for schema setup
        setup_engine = create_async_engine(
            async_db_url,
            echo=False,
            isolation_level="AUTOCOMMIT"
        )
        
        async with setup_engine.connect() as conn:
            # Create test schema
            await conn.execute(text(f"CREATE SCHEMA {test_schema}"))
            
            # Copy ENUM types from public schema to test schema
            for enum_type in POSTGRESQL_ENUM_TYPES:
                try:
                    # Get enum values from public schema
                    result = await conn.execute(text(f"""
                        SELECT e.enumlabel
                        FROM pg_type t 
                        JOIN pg_enum e ON t.oid = e.enumtypid  
                        JOIN pg_catalog.pg_namespace n ON n.oid = t.typnamespace
                        WHERE n.nspname = 'public' AND t.typname = '{enum_type}'
                        ORDER BY e.enumsortorder
                    """))
                    enum_values = [row[0] for row in result]
                    
                    if enum_values:
                        # Create enum type in test schema
                        values_str = ", ".join(f"'{v}'" for v in enum_values)
                        await conn.execute(text(
                            f"CREATE TYPE {test_schema}.{enum_type} AS ENUM ({values_str})"
                        ))
                except Exception:
                    # If enum doesn't exist in public or already exists in test, continue
                    pass
        
        await setup_engine.dispose()
        
        # Create engine with test schema in search_path
        engine = create_async_engine(
            async_db_url,
            echo=False,
            connect_args={"server_settings": {"search_path": test_schema}}
        )
        
        # Create all tables in test schema
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        async_session_maker = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
        
        async with async_session_maker() as session:
            yield session
            await session.close()
        
        # Cleanup: drop test schema
        await engine.dispose()
        cleanup_engine = create_async_engine(
            async_db_url,
            echo=False,
            isolation_level="AUTOCOMMIT"
        )
        async with cleanup_engine.connect() as conn:
            await conn.execute(text(f"DROP SCHEMA {test_schema} CASCADE"))
        await cleanup_engine.dispose()
    else:
        # Use SQLite in-memory
        engine = create_async_engine(
            "sqlite+aiosqlite:///:memory:",
            echo=False
        )
        
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        async_session_maker = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
        
        async with async_session_maker() as session:
            yield session
            await session.close()
        
        await engine.dispose()


@pytest.fixture(scope="function")
async def test_admin_user(test_db):
    """Create a test admin user."""
    user = User(
        id=uuid4(),
        full_name="Test Admin",
        email="admin@test.com",
        password_hash=hash_password("TestPass123!"),
        role="admin"
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest.fixture(scope="function")
async def test_member_user(test_db):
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


@pytest.fixture(scope="function")
async def test_session(test_db, test_admin_user):
    """Create a test session."""
    now = datetime.now(timezone.utc)
    session = Session(
        id=uuid4(),
        title="Test Session",
        purpose="For testing",
        date=now.date(),
        start_time=now - timedelta(minutes=5),
        end_time=now + timedelta(hours=3),
        grace_period_minutes=10,
        boundary_type=BoundaryType.GEOJSON,
        geojson=TEST_BOUNDARY,
        captured_points=None,
        gps_update_interval=15,
        outside_grace_period=15,
        auto_timeout_minutes=30,
        status=SessionStatus.OPEN,
        created_by=test_admin_user.id
    )
    test_db.add(session)
    await test_db.commit()
    await test_db.refresh(session)
    return session
