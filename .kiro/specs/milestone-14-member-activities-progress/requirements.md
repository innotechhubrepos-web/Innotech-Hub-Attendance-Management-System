# Requirements — Milestone 14: Member Activities & Progress Tracking

**Version**: 1.0  
**Status**: Approved  
**Date**: August 2, 2026  

---

## Introduction

Milestone 14 extends the member experience with comprehensive progress tracking and activity history features. Members can now browse their assigned activities, track progress with timeline updates, and view a complete audit trail of their activity history.

This builds on Milestone 13 (Member Activity Features) and Milestone 12 (Activity Management Core).

---

## Glossary

- **Member**: An authenticated user with member role
- **Activity**: A volunteer task or project that can be assigned to members
- **Assignment**: A member's individual assignment to an activity (created by admin)
- **Progress Update**: A timestamped record of progress on an assigned activity
- **Activity History**: Complete audit trail of all activities for a member
- **Timeline**: Chronological display of progress updates, evidence, and feedback
- **Evidence**: Submitted work, documents, photos, or other deliverables
- **Activity Detail**: Full information about a specific activity including progress
- **My Activities**: Dashboard showing member's current and historical assignments

---

## Requirements

### Requirement 1: My Activities Page

**User Story**: As a member, I want to browse my assigned activities, so that I can see what I need to work on and track my progress.

**Success Criteria**:

1. WHEN a member navigates to `/member/activities` THEN the system SHALL display a list of the member's assigned activities
2. WHEN the activities are displayed THEN the system SHALL show each activity with: title, associated event (if any), priority level, assignment status, and latest progress update
3. WHEN multiple activities exist THEN the system SHALL support pagination with configurable page size
4. WHEN no activities are assigned THEN the system SHALL display an empty state message
5. WHEN data is loading THEN the system SHALL display a loading skeleton or spinner
6. WHEN an error occurs loading activities THEN the system SHALL display an error message with retry option
7. WHEN a member clicks on an activity THEN the system SHALL navigate to the activity detail page
8. WHEN the member filters by status THEN the system SHALL display only activities matching the selected status (pending, accepted, in-progress, completed)

**Details**:
- Statuses: pending, accepted, in_progress, completed, declined
- Pagination: 10 items per page by default, configurable
- Latest progress update: most recent update or "No updates yet"
- Responsive design required

**References**: Design Section 2 (Architecture), Section 3 (Component Architecture)

---

### Requirement 2: Member Activity Details Page

**User Story**: As a member, I want to see detailed information about an assigned activity, so that I understand the requirements and can track my progress.

**Success Criteria**:

1. WHEN a member navigates to `/member/activities/:id` THEN the system SHALL display the full activity details including instructions, information, priority, and status
2. WHEN the details are displayed THEN the system SHALL show the submission requirements for the activity
3. WHEN progress exists THEN the system SHALL display a progress timeline component showing all updates chronologically
4. WHEN evidence has been submitted THEN the system SHALL display the submitted evidence within the timeline
5. WHEN the activity has review feedback THEN the system SHALL display all review comments and decisions
6. WHEN the member's status permits actions THEN the system SHALL display only the permitted action buttons (e.g., no abandon after start)
7. WHEN the page loads THEN the system SHALL display a loading state until data is available
8. WHEN an error occurs THEN the system SHALL display an error message with retry option

**Details**:
- Shows full activity instructions and requirements
- Progress timeline is reusable component
- Evidence display shows file previews where supported
- Feedback section shows all review decisions
- Action buttons depend on assignment status

**References**: Design Section 4 (Service Layer), Section 5 (Data Flow)

---

### Requirement 3: Activity Start Workflow

**User Story**: As a member, I want to start an assigned activity, so that I can begin tracking my work and progress.

**Success Criteria**:

1. WHEN a member with pending or accepted status clicks "Start Activity" THEN the system SHALL submit a start request to the backend
2. WHEN the backend confirms the start request THEN the system SHALL update the displayed status to "in_progress"
3. WHEN the activity is started THEN the system SHALL prevent unsupported operations (no abandon, no self-reassignment)
4. WHEN the backend-confirmed state is received THEN the system SHALL refresh the activity detail to reflect all new permitted actions
5. WHEN the start operation succeeds THEN the system SHALL display a success message to the member
6. WHEN the start operation fails THEN the system SHALL display an error message and retain the previous state
7. WHEN the member attempts to start an activity in unsupported status THEN the system SHALL disable the start button and show why
8. WHEN the page displays after start THEN the system SHALL not offer abandon or self-switch actions in the UI

**Details**:
- Backend confirms all state transitions
- No client-side state prediction
- State transitions: pending → in_progress, accepted → in_progress
- Unsupported transitions prevented at backend level
- UI reflects backend reality

**References**: Design Section 5 (Data Flow), Section 7 (Error Handling)

---

### Requirement 4: Progress Update Interface

**User Story**: As a member, I want to submit progress updates on my assigned activities, so that I can record my work and provide evidence of completion.

**Success Criteria**:

1. WHEN a member with in_progress status clicks "Add Progress Update" THEN the system SHALL display a form for entering progress information
2. WHEN the member enters progress information THEN the system SHALL validate all required fields before submission
3. WHEN the member submits a progress update THEN the system SHALL submit the data through the API to the backend
4. WHEN a progress update is submitted successfully THEN the system SHALL refresh the progress timeline to show the new update
5. WHEN the member attempts to submit duplicate progress updates in rapid succession THEN the system SHALL prevent the duplicate and show a message
6. WHEN a progress update is being submitted THEN the system SHALL display a synchronization status indicator
7. WHEN submission fails THEN the system SHALL display an error message and retain the form data
8. WHEN the form is submitted THEN the system SHALL display a success confirmation to the member

**Details**:
- Required fields: description, status
- Optional fields: evidence_ids, hours_spent, notes
- Duplicate prevention: within 5 seconds
- Form validation: no empty descriptions
- Evidence can be attached if uploaded previously

**References**: Design Section 4 (Service Layer), Section 6 (React Query Strategy)

---

### Requirement 5: Progress Timeline Component

**User Story**: As a member, I want to see a chronological timeline of my progress updates, so that I can track the history of my work on an activity.

**Success Criteria**:

1. WHEN progress updates exist THEN the system SHALL display them in a Progress Timeline component in reverse chronological order (newest first)
2. WHEN progress is displayed THEN the system SHALL show the timestamp and description for each update
3. WHEN evidence is associated with a progress update THEN the system SHALL display the evidence within the timeline entry
4. WHEN no progress updates exist THEN the system SHALL display an empty state message
5. WHEN the timeline is loading THEN the system SHALL display a loading skeleton
6. WHEN an error occurs loading the timeline THEN the system SHALL display an error message
7. WHEN historical entries exist THEN the system SHALL preserve them as read-only (no editing)
8. WHEN a member views the timeline THEN the system SHALL load efficiently with pagination if there are many updates

**Details**:
- Timeline component is reusable
- Displays: timestamp, description, evidence, status
- Immutable historical records
- Pagination for large update counts
- Used on activity detail and history pages

**References**: Design Section 3 (Component Architecture), Section 4 (Service Layer)

---

### Requirement 6: Activity History Page

**User Story**: As a member, I want to view a complete history of all my activities, so that I can see what I have accomplished and maintain an audit trail.

**Success Criteria**:

1. WHEN a member navigates to `/member/history` THEN the system SHALL display a chronological list of all member's activities from the Activity History endpoint
2. WHEN the history is displayed THEN the system SHALL show: activity category, activity type, title, description, timestamp, and rendered metadata
3. WHEN multiple activities exist in history THEN the system SHALL support pagination with configurable page size
4. WHEN the member can filter the history THEN the system SHALL support filtering by category and date range
5. WHEN no history exists THEN the system SHALL display an empty state message
6. WHEN data is loading THEN the system SHALL display a loading skeleton or spinner
7. WHEN an error occurs THEN the system SHALL display an error message with retry option
8. WHEN a history entry is displayed THEN the system SHALL show it in read-only mode (no editing)

**Details**:
- Uses documented endpoint: `GET /activity/{user_id}`
- Response includes activity metadata and rendered fields
- Pagination: 20 items per page
- Filtering: category, date range
- Read-only view
- Chronological ordering by timestamp

**References**: Design Section 5 (Data Flow), Section 2 (High-Level Architecture)

---

## Technical Architecture

### Service Layer

```typescript
// Extend activity-management-service.ts
getActivityProgress(activityId: string): Promise<Progress>
submitProgressUpdate(activityId: string, update: ProgressUpdatePayload): Promise<Progress>
startActivity(assignmentId: string): Promise<Assignment>
getActivityHistory(userId: string, filters?: ActivityHistoryFilters): Promise<ActivityHistoryResponse>
```

### React Query Hooks

```typescript
// Query hooks
useMemberActivities(userId: string, filters?: ActivityFilters): UseQueryResult<Activity[]>
useActivityProgress(activityId: string): UseQueryResult<Progress>
useActivityHistory(userId: string, filters?: ActivityHistoryFilters): UseQueryResult<ActivityHistoryResponse>

// Mutation hooks
useStartActivity(assignmentId: string): UseMutationResult<Assignment>
useSubmitProgressUpdate(activityId: string): UseMutationResult<Progress>
```

### API Endpoints

```
GET /member/activities?status=in_progress&skip=0&limit=10
GET /activities/:id
GET /activities/:id/progress
POST /activities/:id/progress
POST /assignments/:id/start
GET /activity/:user_id?skip=0&limit=20
```

### Data Models

```typescript
interface ProgressUpdatePayload {
  status: 'in_progress' | 'completed' | 'needs_revision'
  description: string
  evidence_ids?: string[]
  hours_spent?: number
  notes?: string
}

interface ActivityHistoryFilters {
  category?: string
  start_date?: string
  end_date?: string
  skip?: number
  limit?: number
}

interface ActivityHistoryResponse {
  items: ActivityHistoryItem[]
  total: number
  skip: number
  limit: number
}
```

---

## Verification Checklist

- [ ] Member can navigate to My Activities page
- [ ] My Activities page displays assigned activities correctly
- [ ] Pagination works on My Activities
- [ ] Status filtering works
- [ ] Member can navigate to Activity Details
- [ ] Activity Details displays full information
- [ ] Progress timeline displays all updates
- [ ] Evidence displays in timeline
- [ ] Member can start an activity
- [ ] Start activity updates status correctly
- [ ] Progress update form displays and validates
- [ ] Progress updates appear in timeline
- [ ] Duplicate submission prevention works
- [ ] Timeline component reusable
- [ ] Activity History page displays history
- [ ] Activity History pagination works
- [ ] Activity History filtering works
- [ ] All loading states display correctly
- [ ] All error states display correctly
- [ ] All empty states display correctly
- [ ] Responsive design works on mobile
- [ ] No TypeScript errors
- [ ] No ESLint errors
- [ ] All tests pass

---

## Dependencies

**Milestone 13 (Member Activity Features)**:
- Member assignment operations
- Activity detail information
- Assignment status management
- Member dashboard

**Milestone 12 (Activity Management Core)**:
- Activity CRUD operations
- Service layer patterns
- React Query integration
- Type definitions

**External Services**:
- Activity History endpoint (backend)
- Progress tracking endpoints (backend)
- Evidence storage (backend)

---

## Success Metrics

- ✅ All 6 requirements implemented
- ✅ All acceptance criteria met
- ✅ 100% TypeScript compliance
- ✅ Zero ESLint warnings
- ✅ All tests passing
- ✅ Responsive on mobile (320px+)
- ✅ Accessible (WCAG 2.1 AA)
- ✅ Build succeeds
- ✅ No regressions from M13

---

## Out of Scope

- Advanced analytics or reporting
- Bulk operations on progress
- Email notifications
- Custom progress templates
- Activity recommendations
- Progress forecasting
- Third-party integrations

---

**Document Version**: 1.0  
**Last Updated**: August 2, 2026  
**Status**: ✅ Ready for Design & Implementation
