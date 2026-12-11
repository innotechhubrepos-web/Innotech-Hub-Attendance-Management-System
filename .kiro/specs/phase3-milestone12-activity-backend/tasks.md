# Implementation Plan: Phase 3 Milestone 12 - Activity Management Backend

## Overview

This plan implements the Activity Management backend foundation for the InnoTech Hub Attendance System. The implementation follows the design-first approach, building upon established Phase 1/2 patterns using FastAPI, SQLAlchemy 2.x async ORM, PostgreSQL, and Pydantic v2. The implementation is organized into discrete, incremental steps that build upon each other, with testing integrated throughout.

## Tasks

- [x] 1. Create database migration for activities table
  - Create Alembic migration file with timestamp prefix
  - Define activity_status ENUM (DRAFT, PUBLISHED, CANCELLED, ARCHIVED)
  - Define activity_priority ENUM (LOW, MEDIUM, HIGH, CRITICAL)
  - Create activities table with all columns (id, session_id, title, description, category, priority, status, created_by, cancelled_by, cancelled_reason, cancelled_at, archived_at, created_at, updated_at)
  - Add foreign key constraints (session_id → sessions ON DELETE SET NULL, created_by → users, cancelled_by → users nullable)
  - Add NOT NULL constraints for required fields
  - Create indexes (idx_activities_session, idx_activities_created_by, idx_activities_status, idx_activities_created_at)
  - Implement upgrade() and downgrade() functions
  - Test migration: run upgrade, verify table created, run downgrade, verify table dropped
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9_

- [x] 2. Create Activity SQLAlchemy model
  - [x] 2.1 Create app/models/activity.py with Activity class
    - Define ActivityStatus enum (DRAFT, PUBLISHED, CANCELLED, ARCHIVED)
    - Define ActivityPriority enum (LOW, MEDIUM, HIGH, CRITICAL)
    - Define Activity model extending Base
    - Add all columns matching database schema
    - Set default status = ActivityStatus.DRAFT
    - Set default id = uuid.uuid4
    - Define relationship to Session (back_populates, nullable FK)
    - Define relationship to User for created_by
    - Define relationship to User for cancelled_by (nullable)
    - Add __repr__ method for debugging
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8, 2.9_
  
  - [ ]* 2.2 Write unit tests for Activity model
    - Test Activity creation with required fields
    - Test default status is DRAFT
    - Test UUID generation
    - Test enum values
    - Test relationships (session, creator, canceller)
    - Test __repr__ output
    - _Requirements: 2.1 through 2.9_

- [x] 3. Update model exports and run migration
  - Add Activity import to app/models/__init__.py
  - Ensure Session and User models exist for relationships
  - Run Alembic migration: alembic upgrade head
  - Verify activities table created in database
  - Verify indexes created
  - Verify foreign keys and constraints exist
  - _Requirements: 1.9, 2.1_

- [x] 4. Create Activity Pydantic schemas
  - [x] 4.1 Create app/schemas/activity.py with request/response models
    - Define ActivityCreate with fields (session_id Optional[UUID], title str, description Optional[str], category str, priority str)
    - Add Field validation: title min_length=1 max_length=255
    - Add Field validation: category min_length=1 max_length=100
    - Add Field validation: priority pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$"
    - Define ActivityUpdate with optional fields (title, description, category, priority)
    - Apply same validations to ActivityUpdate fields
    - Define ActivityRead with all activity fields
    - Use ConfigDict(from_attributes=True) for ActivityRead
    - Import from UUID, datetime, Optional, Field, BaseModel, ConfigDict
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9_
  
  - [ ]* 4.2 Write unit tests for Activity schemas
    - Test ActivityCreate validation success
    - Test ActivityCreate validation failures (empty title, invalid priority, too long category)
    - Test ActivityUpdate optional fields
    - Test ActivityRead serialization from ORM object
    - Test session_id optional validation
    - _Requirements: 3.1 through 3.9_

- [x] 5. Implement ActivityService business logic
  - [x] 5.1 Create app/services/activity_service.py with core methods
    - Implement create_activity(data: ActivityCreate, admin_id: UUID, db: AsyncSession) -> Activity
      - Validate session_id exists if provided (query sessions table)
      - Raise HTTPException 404 "SESSION_NOT_FOUND" if session invalid
      - Create Activity with status=DRAFT, created_by=admin_id
      - Set created_at and updated_at to datetime.now(timezone.utc)
      - Persist: db.add(), db.flush(), db.commit(), db.refresh()
      - Return Activity object
    - Implement get_activity(activity_id: UUID, db: AsyncSession) -> Activity
      - Query activities by ID using select()
      - Raise HTTPException 404 "ACTIVITY_NOT_FOUND" if not found
      - Return Activity object
    - Implement list_activities(db, user_id, user_role, session_id=None) -> List[Activity]
      - Build query based on role: admin filters by created_by=user_id, member returns []
      - If session_id provided, add WHERE session_id=session_id
      - Order by created_at DESC
      - Execute query and return results
    - Implement update_activity(activity_id, data: ActivityUpdate, admin_id, db) -> Activity
      - Fetch activity by ID, raise 404 if not found
      - Verify created_by==admin_id, raise 404 if not owner (don't leak info)
      - Check status not CANCELLED, raise HTTPException 409 "ACTIVITY_CANCELLED"
      - Check status not ARCHIVED, raise HTTPException 409 "ACTIVITY_ARCHIVED"
      - Update provided fields (title, description, category, priority)
      - Set updated_at to datetime.now(timezone.utc)
      - Commit and refresh, return updated Activity
    - Import UUID, Optional, List, datetime, timezone, AsyncSession, select, HTTPException, status
    - Import Activity, Session models
    - Import ActivityCreate, ActivityUpdate schemas
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8, 4.9, 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8, 6.9_
  
  - [ ]* 5.2 Write unit tests for ActivityService
    - Test create_activity success (with and without session_id)
    - Test create_activity with invalid session_id (404 SESSION_NOT_FOUND)
    - Test get_activity success
    - Test get_activity not found (404 ACTIVITY_NOT_FOUND)
    - Test list_activities as admin (returns created activities)
    - Test list_activities as member (returns empty list for M12)
    - Test list_activities with session_id filter
    - Test update_activity success
    - Test update_activity not found (404)
    - Test update_activity wrong owner (404)
    - Test update_activity cancelled (409 ACTIVITY_CANCELLED)
    - Test update_activity archived (409 ACTIVITY_ARCHIVED)
    - Test update_activity updates only provided fields
    - Mock database session using AsyncMock
    - _Requirements: 4.1 through 4.9, 5.1 through 5.7, 6.1 through 6.9_

- [x] 6. Create Activity API routes
  - [x] 6.1 Create app/api/activities.py with FastAPI router
    - Create APIRouter with prefix="" (routes include /activities)
    - Implement POST /activities endpoint
      - Use Depends(require_admin) for authentication
      - Use Depends(get_db) for database session
      - Accept ActivityCreate request body
      - Call activity_service.create_activity(data, current_user.id, db)
      - Return ActivityRead with status_code=201
    - Implement GET /activities endpoint
      - Use Depends(get_current_user) for authentication
      - Accept optional session_id: Optional[UUID] = Query(None)
      - Call activity_service.list_activities(db, user.id, user.role, session_id)
      - Return List[ActivityRead]
    - Implement GET /activities/{activity_id} endpoint
      - Use Depends(get_current_user) for authentication
      - Accept activity_id: UUID path parameter
      - Call activity_service.get_activity(activity_id, db)
      - Return ActivityRead
    - Implement PATCH /activities/{activity_id} endpoint
      - Use Depends(require_admin) for authentication
      - Use Depends(get_db) for database session
      - Accept activity_id: UUID path parameter
      - Accept ActivityUpdate request body
      - Call activity_service.update_activity(activity_id, data, current_user.id, db)
      - Return ActivityRead
    - Import APIRouter, Depends, HTTPException, Query
    - Import get_db, get_current_user, require_admin
    - Import ActivityCreate, ActivityUpdate, ActivityRead
    - Import activity_service
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7, 7.8, 7.9, 7.10, 7.11, 7.12, 7.13, 8.1, 8.2, 8.3, 8.4_
  
  - [ ]* 6.2 Write integration tests for Activity API
    - Test POST /activities as admin (201 success)
    - Test POST /activities as non-admin (403 forbidden)
    - Test POST /activities with invalid session_id (404)
    - Test GET /activities as admin (returns created activities)
    - Test GET /activities as member (returns empty list)
    - Test GET /activities with session_id filter
    - Test GET /activities/{id} success (200)
    - Test GET /activities/{id} not found (404)
    - Test PATCH /activities/{id} as admin (200 success)
    - Test PATCH /activities/{id} as non-admin (403)
    - Test PATCH /activities/{id} wrong owner (404)
    - Test PATCH /activities/{id} cancelled activity (409)
    - Use test database with fixtures
    - Use test client for API calls
    - _Requirements: 7.1 through 7.13, 8.1 through 8.4, 9.1 through 9.7, 12.4, 12.5, 12.6_

- [x] 7. Integrate activities router into main app
  - Import activities router in app/main.py
  - Register router: app.include_router(activities.router, prefix="/activities", tags=["activities"])
  - Verify all routes registered in OpenAPI docs
  - Test /docs endpoint shows activities section
  - _Requirements: 7.1, 7.5, 7.8, 7.10_

- [x] 8. Checkpoint - Ensure all tests pass
  - Run unit tests: pytest tests/unit/test_activity_service.py -v
  - Run integration tests: pytest tests/integration/test_activities_api.py -v
  - Run all tests: pytest -v
  - Verify all tests pass
  - Check code coverage: pytest --cov=app.services.activity_service --cov=app.api.activities
  - Ensure >= 80% coverage
  - Fix any failing tests before proceeding
  - _Requirements: 12.1, 12.2, 12.3, 12.4, 12.5, 12.6, 12.7, 12.8_

- [x] 9. Update documentation and verify compliance
  - Verify POST /activities matches API_contract.md lines 1245+
  - Verify GET /activities matches API_contract.md
  - Verify PATCH /activities/{id} matches API_contract.md
  - Verify activities table matches backend_database_schema.md lines 1700+
  - Verify ActivityService follows backend_services.md section 12.14
  - Verify business rules follow rules_backend.md activity rules
  - Update backend/IMPLEMENTATION_STATUS.md with Milestone 12 completion
  - Add entry to changelog.md for Milestone 12
  - _Requirements: 1.9, 11.1 through 11.8_

- [x] 10. Final checkpoint - End-to-end verification
  - Start backend server: uvicorn app.main:app --reload
  - Test /docs shows activities endpoints
  - Manually test POST /activities (create as admin)
  - Manually test GET /activities (list as admin and member)
  - Manually test GET /activities/{id} (retrieve specific)
  - Manually test PATCH /activities/{id} (update as admin)
  - Test error scenarios (404, 403, 409)
  - Verify database state after operations
  - Query activities table directly to confirm data integrity
  - Ensure all tests pass, ask the user if questions arise

## Notes

- Tasks marked with `*` are optional test tasks and can be skipped for faster MVP, but are strongly recommended for quality
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at reasonable breaks
- This milestone establishes foundation only - assignment, progress, evidence, and review come in Milestones 13-15
- Follow existing Phase 1/2 patterns strictly for consistency
- All timestamps must use server UTC time via datetime.now(timezone.utc)
- Use async/await throughout for database operations
- Never trust client-provided data - validate everything server-side
- Database operations are atomic - use transactions properly
- Error responses must match API_contract.md format exactly

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2.1", "3"] },
    { "id": 2, "tasks": ["2.2", "4.1"] },
    { "id": 3, "tasks": ["4.2", "5.1"] },
    { "id": 4, "tasks": ["5.2", "6.1"] },
    { "id": 5, "tasks": ["6.2", "7"] },
    { "id": 6, "tasks": ["8"] },
    { "id": 7, "tasks": ["9"] },
    { "id": 8, "tasks": ["10"] }
  ]
}
```
