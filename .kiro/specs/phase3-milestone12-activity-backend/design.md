# Design Document: Phase 3 Milestone 12 - Activity Management Backend Implementation

## Overview

This milestone implements the Activity Management backend for the InnoTech Hub Attendance System. Activities are independent work items created by administrators, optionally associated with attendance sessions, and assigned to volunteers (members). This implementation provides the foundation for Phase 3's complete activity workflow including creation, assignment, progress tracking, evidence management, and review.

Milestone 12 specifically delivers: the activities database table, Activity model, Activity schemas, ActivityService business logic, and API routes for creating, retrieving, updating, and managing activities. This follows the established Phase 1/2 patterns using FastAPI, SQLAlchemy 2.x async ORM, PostgreSQL, and Pydantic v2.

The backend is authoritative for all business logic, validation, and state management. The API contract is locked and must be implemented exactly as documented.

## Architecture

```mermaid
graph TD
    A[API Routes<br/>app/api/activities.py] --> B[ActivityService<br/>app/services/activity_service.py]
    B --> C[Activity Model<br/>app/models/activity.py]
    C --> D[PostgreSQL<br/>activities table]
    B --> E[Schemas<br/>app/schemas/activity.py]
    A --> E
    F[Alembic Migration] --> D
    G[Admin User] --> A
    H[Member User] --> A
    I[Session Model] -.optional link.-> C
```

## Main Workflow

```mermaid
sequenceDiagram
    participant Admin
    participant API
    participant Service
    participant DB
    
    Admin->>API: POST /activities (create)
    API->>Service: create_activity()
    Service->>Service: Validate business rules
    Service->>DB: Insert activity (status=DRAFT)
    DB-->>Service: Activity created
    Service-->>API: Activity object
    API-->>Admin: 201 Created
    
    Admin->>API: PATCH /activities/{id} (update)
    API->>Service: update_activity()
    Service->>DB: Update activity
    DB-->>Service: Updated
    Service-->>API: Updated activity
    API-->>Admin: 200 OK
    
    Admin->>API: GET /activities (list)
    API->>Service: list_activities()
    Service->>DB: Query with filters
    DB-->>Service: Activities list
    Service-->>API: Filtered activities
    API-->>Admin: 200 OK
    
    Member->>API: GET /activities (list assigned)
    API->>Service: list_activities(member_id)
    Service->>DB: Query assigned only
    DB-->>Service: Assigned activities
    Service-->>API: Assigned list
    API-->>Member: 200 OK


## Components and Interfaces

### Component 1: Activity Model

**Purpose**: SQLAlchemy model representing the activities table

**Interface**:
```python
class ActivityStatus(str, enum.Enum):
    """Activity status enum."""
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    CANCELLED = "CANCELLED"
    ARCHIVED = "ARCHIVED"

class ActivityPriority(str, enum.Enum):
    """Activity priority enum."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class Activity(Base):
    __tablename__ = "activities"
    
    id: UUID
    session_id: Optional[UUID]  # FK to sessions (nullable)
    title: str
    description: Optional[str]
    category: str
    priority: ActivityPriority
    status: ActivityStatus
    created_by: UUID  # FK to users (admin)
    cancelled_by: Optional[UUID]  # FK to users (admin)
    cancelled_reason: Optional[str]
    cancelled_at: Optional[datetime]
    archived_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    
    # Relationships
    session: relationship to Session (nullable)
    creator: relationship to User (created_by)
    canceller: relationship to User (cancelled_by, nullable)
```

**Responsibilities**:
- Map to activities database table
- Define relationships with sessions and users
- Enforce constraints via SQLAlchemy
- Support async ORM operations

**Database Constraints**:
- Primary key: id (UUID v4)
- Foreign keys: session_id → sessions(id) SET NULL, created_by → users(id), cancelled_by → users(id)
- NOT NULL: id, title, category, priority, status, created_by, created_at, updated_at
- Indexes: session_id, created_by, status, created_at

### Component 2: Activity Schemas

**Purpose**: Pydantic v2 models for request/response validation

**Interface**:
```python
class ActivityCreate(BaseModel):
    """Create activity request."""
    session_id: Optional[UUID] = None
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    category: str = Field(..., min_length=1, max_length=100)
    priority: str = Field(..., pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")

class ActivityUpdate(BaseModel):
    """Update activity request (all fields optional)."""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    category: Optional[str] = Field(None, min_length=1, max_length=100)
    priority: Optional[str] = Field(None, pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")

class ActivityRead(BaseModel):
    """Activity response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    session_id: Optional[UUID]
    title: str
    description: Optional[str]
    category: str
    priority: str
    status: str
    created_by: UUID
    cancelled_by: Optional[UUID]
    cancelled_reason: Optional[str]
    cancelled_at: Optional[datetime]
    archived_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
```

**Responsibilities**:
- Validate incoming request data
- Serialize outgoing response data
- Use Pydantic v2.10.3 with ConfigDict
- Follow existing schema patterns from Phase 1/2

### Component 3: ActivityService

**Purpose**: Business logic for activity management

**Interface**:
```python
async def create_activity(
    data: ActivityCreate,
    admin_id: UUID,
    db: AsyncSession
) -> Activity:
    """Create a new activity (admin only)."""

async def get_activity(
    activity_id: UUID,
    db: AsyncSession
) -> Activity:
    """Get activity by ID."""

async def list_activities(
    db: AsyncSession,
    user_id: UUID,
    user_role: str,
    session_id: Optional[UUID] = None
) -> List[Activity]:
    """List activities (filtered by role and session)."""

async def update_activity(
    activity_id: UUID,
    data: ActivityUpdate,
    admin_id: UUID,
    db: AsyncSession
) -> Activity:
    """Update an activity (admin only, not cancelled/archived)."""
```

**Responsibilities**:
- Validate business rules before database operations
- Enforce authorization (admin vs member)
- Create, read, update activities
- Filter activities by role: admin sees all their activities, members see only assigned
- Prevent updates to cancelled or archived activities
- Handle database transactions
- Raise HTTPException with proper error codes

**Business Rules**:
- Only admins can create activities
- New activities start in DRAFT status
- Only admins can update activities
- Cannot update CANCELLED or ARCHIVED activities
- Admin sees all activities they created
- Members see only activities assigned to them (Milestone 13 will implement assignments)
- session_id is optional (activities can exist independently)
- If session_id provided, must validate session exists

### Component 4: Activity API Routes

**Purpose**: FastAPI route handlers for activity endpoints

**Interface**:
```python
@router.post("/activities", response_model=ActivityRead, status_code=201)
async def create_activity(...)
    """Create a new activity (admin only)."""

@router.get("/activities", response_model=List[ActivityRead])
async def list_activities(...)
    """List activities (role-based filtering)."""

@router.get("/activities/{activity_id}", response_model=ActivityRead)
async def get_activity(...)
    """Get activity by ID."""

@router.patch("/activities/{activity_id}", response_model=ActivityRead)
async def update_activity(...)
    """Update activity (admin only)."""
```

**Responsibilities**:
- Parse and validate HTTP requests
- Authenticate and authorize users
- Delegate business logic to ActivityService
- Format and return HTTP responses
- Handle errors and return proper status codes
- Follow Phase 1/2 patterns (thin route handlers)

### Component 5: Alembic Migration

**Purpose**: Create activities table in PostgreSQL

**Responsibilities**:
- Create activities table with all columns
- Create enums: activity_status, activity_priority
- Create foreign keys with proper constraints
- Create indexes for performance
- Support rollback (downgrade)

## Data Models

### Model 1: Activity

```python
{
    "id": "uuid",
    "session_id": "uuid | null",
    "title": "string (1-255 chars)",
    "description": "string | null",
    "category": "string (1-100 chars)",
    "priority": "LOW | MEDIUM | HIGH | CRITICAL",
    "status": "DRAFT | PUBLISHED | CANCELLED | ARCHIVED",
    "created_by": "uuid (admin user)",
    "cancelled_by": "uuid | null (admin user)",
    "cancelled_reason": "string | null",
    "cancelled_at": "datetime | null",
    "archived_at": "datetime | null",
    "created_at": "datetime (server time UTC)",
    "updated_at": "datetime (server time UTC)"
}
```

**Validation Rules**:
- title: required, 1-255 characters
- category: required, 1-100 characters
- priority: required, one of enum values
- status: defaults to DRAFT
- created_by: required, must be admin user
- session_id: optional, if provided must reference existing session
- Timestamps generated by server

## Algorithmic Pseudocode

### Algorithm 1: Create Activity

```pascal
ALGORITHM create_activity(data, admin_id, db)
INPUT: data (ActivityCreate), admin_id (UUID), db (AsyncSession)
OUTPUT: Activity

BEGIN
  // Precondition: admin_id belongs to authenticated admin user
  ASSERT admin_id IS NOT NULL
  ASSERT data.title IS NOT NULL
  ASSERT data.category IS NOT NULL
  ASSERT data.priority IN [LOW, MEDIUM, HIGH, CRITICAL]
  
  // Validate optional session_id
  IF data.session_id IS NOT NULL THEN
    session ← SELECT * FROM sessions WHERE id = data.session_id
    IF session IS NULL THEN
      RAISE HTTPException(404, "SESSION_NOT_FOUND")
    END IF
  END IF
  
  // Create activity with DRAFT status
  activity ← NEW Activity {
    id: uuid_generate_v4(),
    session_id: data.session_id,
    title: data.title,
    description: data.description,
    category: data.category,
    priority: ActivityPriority[data.priority],
    status: ActivityStatus.DRAFT,
    created_by: admin_id,
    cancelled_by: NULL,
    cancelled_reason: NULL,
    cancelled_at: NULL,
    archived_at: NULL,
    created_at: NOW(UTC),
    updated_at: NOW(UTC)
  }
  
  // Persist to database
  db.add(activity)
  AWAIT db.flush()
  AWAIT db.commit()
  AWAIT db.refresh(activity)
  
  // Postcondition: Activity created with DRAFT status
  ASSERT activity.id IS NOT NULL
  ASSERT activity.status = ActivityStatus.DRAFT
  ASSERT activity.created_by = admin_id
  
  RETURN activity
END
```

**Preconditions:**
- admin_id is valid authenticated admin user UUID
- data.title is non-empty string (1-255 chars)
- data.category is non-empty string (1-100 chars)
- data.priority is valid enum value
- If data.session_id provided, session exists

**Postconditions:**
- Activity record created in database
- activity.status = DRAFT
- activity.created_by = admin_id
- activity.id is valid UUID
- Timestamps set to server UTC time

### Algorithm 2: Update Activity

```pascal
ALGORITHM update_activity(activity_id, data, admin_id, db)
INPUT: activity_id (UUID), data (ActivityUpdate), admin_id (UUID), db (AsyncSession)
OUTPUT: Activity

BEGIN
  // Precondition: admin_id belongs to authenticated admin user
  ASSERT admin_id IS NOT NULL
  ASSERT activity_id IS NOT NULL
  
  // Fetch activity
  activity ← SELECT * FROM activities WHERE id = activity_id
  IF activity IS NULL THEN
    RAISE HTTPException(404, "ACTIVITY_NOT_FOUND")
  END IF
  
  // Verify ownership (admin can only update their own activities)
  IF activity.created_by ≠ admin_id THEN
    RAISE HTTPException(404, "ACTIVITY_NOT_FOUND")  // Don't leak ownership info
  END IF
  
  // Prevent updates to cancelled or archived activities
  IF activity.status = ActivityStatus.CANCELLED THEN
    RAISE HTTPException(409, "ACTIVITY_CANCELLED")
  END IF
  
  IF activity.status = ActivityStatus.ARCHIVED THEN
    RAISE HTTPException(409, "ACTIVITY_ARCHIVED")
  END IF
  
  // Update fields if provided
  IF data.title IS NOT NULL THEN
    activity.title ← data.title
  END IF
  
  IF data.description IS NOT NULL THEN
    activity.description ← data.description
  END IF
  
  IF data.category IS NOT NULL THEN
    activity.category ← data.category
  END IF
  
  IF data.priority IS NOT NULL THEN
    activity.priority ← ActivityPriority[data.priority]
  END IF
  
  // Update timestamp
  activity.updated_at ← NOW(UTC)
  
  // Persist changes
  AWAIT db.commit()
  AWAIT db.refresh(activity)
  
  // Postcondition: Activity updated, status unchanged
  ASSERT activity.updated_at > activity.created_at
  ASSERT activity.status NOT IN [CANCELLED, ARCHIVED]
  
  RETURN activity
END
```

**Preconditions:**
- activity_id references existing activity
- admin_id created the activity (ownership)
- Activity status is DRAFT or PUBLISHED (not CANCELLED/ARCHIVED)
- If fields provided in data, they meet validation rules

**Postconditions:**
- Activity fields updated as specified
- activity.updated_at reflects new timestamp
- activity.status unchanged
- activity.created_by unchanged

### Algorithm 3: List Activities

```pascal
ALGORITHM list_activities(db, user_id, user_role, session_id)
INPUT: db (AsyncSession), user_id (UUID), user_role (string), session_id (UUID | NULL)
OUTPUT: List[Activity]

BEGIN
  // Precondition: user_id and user_role are valid
  ASSERT user_id IS NOT NULL
  ASSERT user_role IN ["admin", "member"]
  
  // Build base query
  query ← SELECT * FROM activities
  
  // Apply role-based filtering
  IF user_role = "admin" THEN
    // Admin sees all activities they created
    query ← query WHERE created_by = user_id
  ELSE IF user_role = "member" THEN
    // Member sees only assigned activities (requires JOIN with assignments)
    // For Milestone 12: return empty list (assignments not yet implemented)
    RETURN []
  END IF
  
  // Apply optional session filter
  IF session_id IS NOT NULL THEN
    query ← query AND session_id = session_id
  END IF
  
  // Order by creation date (newest first)
  query ← query ORDER BY created_at DESC
  
  // Execute query
  result ← AWAIT db.execute(query)
  activities ← result.scalars().all()
  
  // Postcondition: Activities filtered by role and session
  ASSERT ALL activity IN activities: (
    user_role = "admin" IMPLIES activity.created_by = user_id
  )
  
  RETURN activities
END
```

**Preconditions:**
- user_id is valid authenticated user
- user_role is "admin" or "member"
- If session_id provided, references existing session

**Postconditions:**
- Admin receives activities where created_by = user_id
- Member receives empty list (assignments come in Milestone 13)
- Results ordered by created_at descending
- If session_id filter provided, all results have matching session_id

### Algorithm 4: Get Activity

```pascal
ALGORITHM get_activity(activity_id, db)
INPUT: activity_id (UUID), db (AsyncSession)
OUTPUT: Activity

BEGIN
  // Precondition: activity_id is valid UUID
  ASSERT activity_id IS NOT NULL
  
  // Fetch activity
  activity ← SELECT * FROM activities WHERE id = activity_id
  
  // Check if exists
  IF activity IS NULL THEN
    RAISE HTTPException(404, "ACTIVITY_NOT_FOUND")
  END IF
  
  // Postcondition: Activity found and returned
  ASSERT activity.id = activity_id
  
  RETURN activity
END
```

**Preconditions:**
- activity_id is valid UUID
- Activity exists in database

**Postconditions:**
- Activity object returned
- activity.id matches requested activity_id

## Example Usage

### Example 1: Create Activity

```python
# Admin creates a new activity
from app.schemas.activity import ActivityCreate

data = ActivityCreate(
    session_id=UUID("b2c3d4e5-0001-4a5b-9c6d-abcdef111111"),
    title="Stage Setup",
    description="Prepare stage for workshop",
    category="Event Preparation",
    priority="HIGH"
)

activity = await activity_service.create_activity(
    data=data,
    admin_id=admin_user.id,
    db=db_session
)

# Result:
# Activity(
#     id=UUID(...),
#     session_id=UUID("b2c3d4e5-0001-4a5b-9c6d-abcdef111111"),
#     title="Stage Setup",
#     status=ActivityStatus.DRAFT,
#     priority=ActivityPriority.HIGH,
#     created_by=admin_user.id,
#     created_at=datetime(2026, 9, 1, 8, 0, 0),
#     ...
# )
```

### Example 2: Update Activity

```python
# Admin updates activity title and priority
from app.schemas.activity import ActivityUpdate

data = ActivityUpdate(
    title="Stage Setup and Sound Check",
    priority="CRITICAL"
)

updated_activity = await activity_service.update_activity(
    activity_id=activity.id,
    data=data,
    admin_id=admin_user.id,
    db=db_session
)

# Result: Activity updated with new title and priority
```

### Example 3: List Activities (Admin)

```python
# Admin lists all their activities
activities = await activity_service.list_activities(
    db=db_session,
    user_id=admin_user.id,
    user_role="admin",
    session_id=None  # No filter
)

# Result: All activities created by this admin
```

### Example 4: List Activities (Member)

```python
# Member lists assigned activities
activities = await activity_service.list_activities(
    db=db_session,
    user_id=member_user.id,
    user_role="member",
    session_id=None
)

# Result: Empty list for Milestone 12 (assignments in Milestone 13)
```

### Example 5: Error Handling - Update Cancelled Activity

```python
# Try to update a cancelled activity
from fastapi import HTTPException

try:
    await activity_service.update_activity(
        activity_id=cancelled_activity.id,
        data=ActivityUpdate(title="New Title"),
        admin_id=admin_user.id,
        db=db_session
    )
except HTTPException as e:
    # e.status_code = 409
    # e.detail = {"code": "ACTIVITY_CANCELLED", "message": "..."}
    pass
```

## Error Handling

### Error Scenario 1: Activity Not Found

**Condition**: Activity ID does not exist or admin doesn't own it
**Response**: 404 NOT_FOUND
**Recovery**: Return proper error response, do not expose ownership info

### Error Scenario 2: Session Not Found

**Condition**: session_id provided but session doesn't exist
**Response**: 404 SESSION_NOT_FOUND
**Recovery**: Return error, activity not created

### Error Scenario 3: Update Cancelled Activity

**Condition**: Attempting to update activity with status=CANCELLED
**Response**: 409 ACTIVITY_CANCELLED
**Recovery**: Return error, no changes made

### Error Scenario 4: Update Archived Activity

**Condition**: Attempting to update activity with status=ARCHIVED
**Response**: 409 ACTIVITY_ARCHIVED
**Recovery**: Return error, no changes made

### Error Scenario 5: Unauthorized Access

**Condition**: Non-admin user attempts to create/update activity
**Response**: 403 FORBIDDEN
**Recovery**: Return error via FastAPI dependency (require_admin)

## Testing Strategy

### Unit Testing Approach

Test ActivityService business logic in isolation with mocked database:

**Test Cases**:
1. **create_activity_success**: Verify activity created with DRAFT status
2. **create_activity_with_session**: Verify session_id properly linked
3. **create_activity_invalid_session**: Verify 404 when session doesn't exist
4. **update_activity_success**: Verify fields updated, status unchanged
5. **update_activity_not_found**: Verify 404 for non-existent activity
6. **update_activity_wrong_owner**: Verify 404 when admin doesn't own
7. **update_activity_cancelled**: Verify 409 for cancelled activity
8. **update_activity_archived**: Verify 409 for archived activity
9. **list_activities_admin**: Verify admin sees only their activities
10. **list_activities_member**: Verify member gets empty list (Milestone 12)
11. **list_activities_with_session_filter**: Verify filtering works
12. **get_activity_success**: Verify activity retrieved by ID
13. **get_activity_not_found**: Verify 404 for invalid ID

### Property-Based Testing Approach

Not applicable for Milestone 12. Activity management is primarily about database CRUD operations and state management, which are better tested with example-based unit tests and integration tests. Property-based tests will be valuable in Milestone 13 (assignment conflicts) and Milestone 14 (evidence validation).

### Integration Testing Approach

Test complete API endpoints with real database:

**Test Cases**:
1. **POST /activities** - Create activity as admin
2. **POST /activities** - Reject non-admin user (403)
3. **GET /activities** - List activities as admin
4. **GET /activities** - List activities as member (empty for M12)
5. **GET /activities?session_id=X** - Filter by session
6. **GET /activities/{id}** - Get specific activity
7. **PATCH /activities/{id}** - Update activity as admin
8. **PATCH /activities/{id}** - Reject update to cancelled activity
9. **PATCH /activities/{id}** - Reject non-owner admin

## Performance Considerations

- **Database Indexes**: Create indexes on session_id, created_by, status, created_at for efficient querying
- **Query Optimization**: Use SQLAlchemy async operations, avoid N+1 queries
- **Pagination**: Not implemented in Milestone 12, consider for future if activity lists grow large
- **Connection Pooling**: Already configured in Phase 1/2

## Security Considerations

- **Authorization**: Only admins can create/update activities (enforced by require_admin dependency)
- **Ownership Validation**: Admin can only update/view their own activities
- **Input Validation**: Pydantic schemas validate all input data
- **SQL Injection Prevention**: SQLAlchemy parameterized queries prevent injection
- **Don't Leak Info**: Return 404 instead of 403 when ownership validation fails
- **Server Time**: All timestamps use server UTC time, never trust client time

## Dependencies

- **FastAPI**: Web framework for API routes
- **SQLAlchemy 2.x**: Async ORM for database operations
- **Pydantic v2.10.3**: Request/response validation with ConfigDict
- **PostgreSQL**: Primary database
- **Alembic**: Database migrations
- **asyncpg**: PostgreSQL async driver
- **UUID**: Python uuid library for ID generation

**Internal Dependencies**:
- `app.core.database`: AsyncSession, get_db
- `app.core.security`: get_current_user, require_admin, require_member
- `app.models.user`: User model
- `app.models.session`: Session model (for optional FK validation)
