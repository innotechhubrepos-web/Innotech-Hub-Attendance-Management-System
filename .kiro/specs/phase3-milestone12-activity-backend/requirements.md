# Requirements Document: Phase 3 Milestone 12 - Activity Management Backend

## Introduction

This document specifies the functional requirements for implementing Activity Management backend functionality in the InnoTech Hub Attendance System. Activities are independent work items created by administrators and assigned to volunteers during events. This milestone establishes the foundation for the complete activity workflow by implementing core CRUD operations, business logic, and API endpoints for activity management.

The implementation must strictly follow the locked API contract documented in API_contract.md, the database schema in backend_database_schema.md, the service architecture in backend_services.md, and business rules in rules_backend.md. All requirements derive from the approved design document and existing Phase 1/2 implementation patterns.

## Glossary

- **System**: The InnoTech Hub Attendance System backend
- **Admin**: Administrator user with role="admin"
- **Member**: Volunteer user with role="member"
- **Activity**: An independent work item created by an administrator
- **Assignment**: The relationship between an activity and a specific member (Milestone 13)
- **Session**: An attendance event (optional parent of an activity)
- **Activity_Service**: Backend service handling activity business logic
- **Activity_Model**: SQLAlchemy ORM model for activities table
- **Activity_Schema**: Pydantic validation models for API requests/responses
- **Activity_Status**: Enumeration of activity lifecycle states (DRAFT, PUBLISHED, CANCELLED, ARCHIVED)
- **Activity_Priority**: Enumeration of priority levels (LOW, MEDIUM, HIGH, CRITICAL)

## Requirements

### Requirement 1: Database Schema

**User Story:** As a database administrator, I want the activities table properly defined, so that activity data is stored with referential integrity and proper constraints.

#### Acceptance Criteria

1. THE System SHALL create an activities table with UUID primary key
2. THE System SHALL create activity_status ENUM with values (DRAFT, PUBLISHED, CANCELLED, ARCHIVED)
3. THE System SHALL create activity_priority ENUM with values (LOW, MEDIUM, HIGH, CRITICAL)
4. THE activities table SHALL have foreign key session_id referencing sessions(id) with ON DELETE SET NULL
5. THE activities table SHALL have foreign key created_by referencing users(id)
6. THE activities table SHALL have foreign key cancelled_by referencing users(id) allowing NULL
7. THE System SHALL create indexes on activities(session_id, created_by, status, created_at)
8. THE activities table SHALL enforce NOT NULL constraints on (id, title, category, priority, status, created_by, created_at, updated_at)
9. THE System SHALL provide Alembic migration with upgrade and downgrade functions

### Requirement 2: Activity Model

**User Story:** As a backend developer, I want an Activity SQLAlchemy model, so that I can perform async ORM operations on activity data.

#### Acceptance Criteria

1. THE Activity_Model SHALL define all columns matching the database schema
2. THE Activity_Model SHALL use SQLAlchemy async Base class
3. THE Activity_Model SHALL define relationship to Session (nullable, foreign key session_id)
4. THE Activity_Model SHALL define relationship to User for created_by
5. THE Activity_Model SHALL define relationship to User for cancelled_by (nullable)
6. THE Activity_Model SHALL use ActivityStatus and ActivityPriority enums
7. THE Activity_Model SHALL set default status to ActivityStatus.DRAFT
8. THE Activity_Model SHALL generate UUID v4 for id column
9. THE Activity_Model SHALL auto-generate created_at and updated_at timestamps

### Requirement 3: Activity Schemas

**User Story:** As a backend developer, I want Pydantic schemas for activity requests and responses, so that API data is validated correctly.

#### Acceptance Criteria

1. THE Activity_Schema SHALL define ActivityCreate with fields (session_id: Optional[UUID], title: str, description: Optional[str], category: str, priority: str)
2. THE ActivityCreate schema SHALL validate title length between 1 and 255 characters
3. THE ActivityCreate schema SHALL validate category length between 1 and 100 characters
4. THE ActivityCreate schema SHALL validate priority matches pattern "^(LOW|MEDIUM|HIGH|CRITICAL)$"
5. THE Activity_Schema SHALL define ActivityUpdate with all optional fields (title, description, category, priority)
6. THE ActivityUpdate schema SHALL apply same validation rules as ActivityCreate when fields provided
7. THE Activity_Schema SHALL define ActivityRead with all activity fields using ConfigDict(from_attributes=True)
8. THE ActivityRead schema SHALL use Pydantic v2.10.3 configuration
9. THE Activity_Schema SHALL serialize enum values as strings in responses

### Requirement 4: Activity Creation

**User Story:** As an administrator, I want to create new activities, so that I can define work items for volunteers.

#### Acceptance Criteria

1. WHEN an admin creates an activity, THE Activity_Service SHALL validate all required fields (title, category, priority)
2. WHEN session_id is provided, THE Activity_Service SHALL verify the session exists
3. WHEN session_id references non-existent session, THE Activity_Service SHALL raise HTTPException with status 404 and code "SESSION_NOT_FOUND"
4. WHEN an admin creates an activity, THE Activity_Service SHALL set status to ActivityStatus.DRAFT
5. WHEN an admin creates an activity, THE Activity_Service SHALL set created_by to the admin's user ID
6. WHEN an admin creates an activity, THE Activity_Service SHALL set created_at and updated_at to server UTC time
7. WHEN an admin creates an activity, THE Activity_Service SHALL persist the activity to the database
8. WHEN an activity is created successfully, THE Activity_Service SHALL return the created Activity object
9. WHERE session_id is NULL, THE Activity_Service SHALL create an independent activity (not linked to any session)

### Requirement 5: Activity Retrieval

**User Story:** As a user, I want to retrieve activity information, so that I can view activity details.

#### Acceptance Criteria

1. WHEN retrieving an activity by ID, THE Activity_Service SHALL query the database for the activity
2. WHEN the activity exists, THE Activity_Service SHALL return the Activity object
3. WHEN the activity does not exist, THE Activity_Service SHALL raise HTTPException with status 404 and code "ACTIVITY_NOT_FOUND"
4. WHEN an admin lists activities, THE Activity_Service SHALL return only activities where created_by equals the admin's user ID
5. WHEN a member lists activities, THE Activity_Service SHALL return an empty list (assignments not implemented in Milestone 12)
6. WHERE session_id filter is provided, THE Activity_Service SHALL return only activities with matching session_id
7. WHEN listing activities, THE Activity_Service SHALL order results by created_at descending
8. THE Activity_Service SHALL support async database operations for all retrieval methods

### Requirement 6: Activity Updates

**User Story:** As an administrator, I want to update activity details, so that I can correct or modify activity information.

#### Acceptance Criteria

1. WHEN an admin updates an activity, THE Activity_Service SHALL verify the activity exists
2. WHEN the activity does not exist, THE Activity_Service SHALL raise HTTPException with status 404 and code "ACTIVITY_NOT_FOUND"
3. WHEN an admin updates an activity, THE Activity_Service SHALL verify the admin created the activity (created_by equals admin's user ID)
4. WHEN an admin attempts to update an activity they did not create, THE Activity_Service SHALL raise HTTPException with status 404 and code "ACTIVITY_NOT_FOUND"
5. WHEN an activity has status CANCELLED, THE Activity_Service SHALL raise HTTPException with status 409 and code "ACTIVITY_CANCELLED"
6. WHEN an activity has status ARCHIVED, THE Activity_Service SHALL raise HTTPException with status 409 and code "ACTIVITY_ARCHIVED"
7. WHEN an admin updates an activity, THE Activity_Service SHALL update only fields provided in the request
8. WHEN an admin updates an activity, THE Activity_Service SHALL set updated_at to current server UTC time
9. WHEN an activity is updated successfully, THE Activity_Service SHALL persist changes and return the updated Activity object

### Requirement 7: Activity API Routes

**User Story:** As a frontend developer, I want RESTful API endpoints for activity management, so that I can integrate activity features in the UI.

#### Acceptance Criteria

1. THE System SHALL provide POST /activities endpoint for creating activities
2. THE POST /activities endpoint SHALL require admin authentication
3. THE POST /activities endpoint SHALL accept ActivityCreate schema in request body
4. THE POST /activities endpoint SHALL return ActivityRead schema with status 201 on success
5. THE System SHALL provide GET /activities endpoint for listing activities
6. THE GET /activities endpoint SHALL accept optional session_id query parameter
7. THE GET /activities endpoint SHALL return role-filtered activity list (admin sees created, member sees empty for M12)
8. THE System SHALL provide GET /activities/{activity_id} endpoint for retrieving single activity
9. THE GET /activities/{activity_id} endpoint SHALL return ActivityRead schema with status 200 on success
10. THE System SHALL provide PATCH /activities/{activity_id} endpoint for updating activities
11. THE PATCH /activities/{activity_id} endpoint SHALL require admin authentication
12. THE PATCH /activities/{activity_id} endpoint SHALL accept ActivityUpdate schema in request body
13. THE PATCH /activities/{activity_id} endpoint SHALL return ActivityRead schema with status 200 on success

### Requirement 8: Authorization and Security

**User Story:** As a system administrator, I want proper authorization controls, so that only authorized users can perform activity operations.

#### Acceptance Criteria

1. THE System SHALL enforce admin-only access for POST /activities endpoint
2. THE System SHALL enforce admin-only access for PATCH /activities/{activity_id} endpoint
3. WHEN a non-admin user attempts admin-only operations, THE System SHALL return HTTPException with status 403 and code "FORBIDDEN"
4. WHEN an admin attempts to update another admin's activity, THE System SHALL return HTTPException with status 404 (not 403) to avoid leaking ownership information
5. THE System SHALL use FastAPI dependency injection for authentication (get_current_user, require_admin, require_member)
6. THE System SHALL validate user identity from JWT token for all protected endpoints
7. THE System SHALL never expose password hashes, JWT secrets, or other sensitive data in responses or logs

### Requirement 9: Error Handling

**User Story:** As a developer, I want consistent error handling, so that I can properly handle failures in the frontend.

#### Acceptance Criteria

1. THE System SHALL return HTTPException with proper status codes and error detail objects
2. WHEN validation fails, THE System SHALL return status 422 with validation error details
3. WHEN a resource is not found, THE System SHALL return status 404 with code "ACTIVITY_NOT_FOUND" or "SESSION_NOT_FOUND"
4. WHEN authorization fails, THE System SHALL return status 403 with code "FORBIDDEN"
5. WHEN business rule violations occur, THE System SHALL return status 409 with descriptive error codes (ACTIVITY_CANCELLED, ACTIVITY_ARCHIVED)
6. THE System SHALL use consistent error response format matching API_contract.md
7. THE System SHALL log errors appropriately without exposing sensitive information

### Requirement 10: Database Transactions

**User Story:** As a backend developer, I want proper transaction management, so that database operations are atomic and consistent.

#### Acceptance Criteria

1. THE Activity_Service SHALL use async database sessions for all operations
2. WHEN creating an activity, THE Activity_Service SHALL commit the transaction after successful insert
3. WHEN updating an activity, THE Activity_Service SHALL commit the transaction after successful update
4. WHEN validation fails before database operations, THE Activity_Service SHALL not start a transaction
5. WHEN database operations fail, THE System SHALL rollback the transaction automatically
6. THE Activity_Service SHALL use db.flush() before db.commit() to catch integrity violations
7. THE Activity_Service SHALL use db.refresh() after commit to ensure ORM object reflects database state

### Requirement 11: Code Quality and Patterns

**User Story:** As a backend maintainer, I want code that follows established patterns, so that the codebase remains consistent and maintainable.

#### Acceptance Criteria

1. THE Activity_Service SHALL follow the service pattern established in Phase 1/2 (dependency injection, async methods)
2. THE Activity_Model SHALL follow the model pattern established in Phase 1/2 (SQLAlchemy Base, relationships, constraints)
3. THE Activity_Schema SHALL follow the schema pattern established in Phase 1/2 (Pydantic v2, ConfigDict, Field validators)
4. THE Activity API routes SHALL follow the route pattern established in Phase 1/2 (thin handlers, service delegation)
5. THE System SHALL use typing hints for all function parameters and return values
6. THE System SHALL use docstrings for all public functions and classes
7. THE Alembic migration SHALL follow existing migration patterns (descriptive names, up/down functions, indexes)
8. THE System SHALL maintain separation of concerns (routes handle HTTP, services handle business logic, models handle data)

### Requirement 12: Testing Infrastructure

**User Story:** As a QA engineer, I want comprehensive tests, so that activity management functionality is verified before deployment.

#### Acceptance Criteria

1. THE System SHALL provide unit tests for Activity_Service covering all CRUD operations
2. THE System SHALL provide unit tests for validation scenarios (invalid session, cancelled activity updates)
3. THE System SHALL provide unit tests for authorization scenarios (admin-only operations, ownership checks)
4. THE System SHALL provide integration tests for all API endpoints
5. THE integration tests SHALL use real database with test fixtures
6. THE integration tests SHALL verify complete request/response cycle
7. THE System SHALL achieve minimum 80% code coverage for Activity_Service
8. THE tests SHALL follow existing test patterns from Phase 1/2 (pytest, async tests, fixtures)
