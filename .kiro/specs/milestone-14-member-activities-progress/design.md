# Design Document — Milestone 14: Member Activities & Progress Tracking

**Version**: 1.0  
**Status**: Complete  
**Date**: August 2, 2026  

---

## Table of Contents

1. High-Level Architecture
2. Component Architecture
3. Data Flow
4. Service Layer Design
5. React Query Strategy
6. Error Handling
7. UI/UX Considerations
8. Implementation Notes

---

## 1. High-Level Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    MEMBER EXPERIENCE LAYER                 │
│                    (Milestone 14)                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ My Activities│  │   Activity   │  │   Activity   │     │
│  │    Page      │  │   Details    │  │   History    │     │
│  │              │  │   Page       │  │   Page       │     │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘     │
│         │                 │                 │               │
│         └─────────────────┼─────────────────┘               │
│                           │                                 │
│  ┌────────────────────────▼─────────────────────────────┐  │
│  │          React Query (Data Management)              │  │
│  │  - useMemberActivities                              │  │
│  │  - useActivityProgress                              │  │
│  │  - useActivityHistory                               │  │
│  │  - useStartActivity (mutation)                       │  │
│  │  - useSubmitProgressUpdate (mutation)                │  │
│  └────────────────┬───────────────────────┬─────────────┘  │
│                   │                       │                 │
│  ┌────────────────▼────────┐  ┌──────────▼──────────────┐  │
│  │ Activity Management     │  │ Reusable Components     │  │
│  │ Service                 │  │ - Timeline              │  │
│  │                         │  │ - Progress Form         │  │
│  │ + getActivityProgress   │  │ - Evidence Display      │  │
│  │ + submitProgressUpdate  │  │                         │  │
│  │ + startActivity         │  │                         │  │
│  │ + getActivityHistory    │  │                         │  │
│  └────────────┬────────────┘  └──────────────┬──────────┘  │
│               │                              │               │
│  ┌────────────▼──────────────────────────────▼──────────┐  │
│  │         Centralized API Client                      │  │
│  │         (activity-management-service)               │  │
│  └─────────────┬──────────────────────────────┬────────┘  │
│                │                              │             │
└────────────────┼──────────────────────────────┼─────────────┘
                 │                              │
         ┌───────▼──────────────┬───────────────▼────┐
         │   BACKEND API        │                    │
         ├──────────────────────┤                    │
         │ Activity Endpoints   │  ← HTTP Requests   │
         │ Progress Endpoints   │  ← Error Handling  │
         │ Assignment Endpoints │                    │
         │ History Endpoint     │                    │
         └──────────────────────┴────────────────────┘
```

### Key Components

**Pages**:
- `MemberActivitiesPage` — Browse assigned activities
- `MemberActivityDetailPage` — View activity with progress
- `MemberActivityHistoryPage` — View complete history

**Components**:
- `ActivityProgressTimeline` — Chronological progress display
- `ProgressUpdateForm` — Submit progress updates
- `EvidenceDisplay` — Show submitted evidence

**Hooks**:
- `useMemberActivities` — Get member's activities
- `useActivityProgress` — Get activity progress
- `useActivityHistory` — Get activity history
- `useStartActivity` — Mutation to start activity
- `useSubmitProgressUpdate` — Mutation to submit progress

**Service**:
- Extended `activity-management-service` with new methods

---

## 2. Component Architecture

### Pages

#### MemberActivitiesPage

```typescript
interface MemberActivitiesPageProps {
  userId: string
}

// Component Flow:
// 1. Load member's activities (useMemberActivities)
// 2. Display list with pagination and filtering
// 3. On click activity → navigate to detail page
// 4. Handle loading, error, empty states

// Features:
// - Status filtering (pending, accepted, in_progress, completed)
// - Pagination (10 items per page)
// - Sort by latest update
// - Responsive grid/list layout
```

#### MemberActivityDetailPage

```typescript
interface MemberActivityDetailPageProps {
  activityId: string
  assignmentId: string
}

// Component Flow:
// 1. Load activity details
// 2. Load progress data
// 3. Display activity info
// 4. Render progress timeline
// 5. Show action buttons based on status
// 6. Handle form submissions (start, progress update)

// Features:
// - Full activity information display
// - Progress timeline (via component)
// - Evidence display
// - Feedback section
// - Status-based action buttons
// - Loading and error states
```

#### MemberActivityHistoryPage

```typescript
interface MemberActivityHistoryPageProps {
  userId: string
}

// Component Flow:
// 1. Load activity history (useActivityHistory)
// 2. Display chronological list
// 3. Support pagination and filtering
// 4. Render timeline entries

// Features:
// - Chronological display (newest first)
// - Category and date filtering
// - Pagination (20 items per page)
// - Metadata rendering
// - Empty and error states
```

### Reusable Components

#### ActivityProgressTimeline

```typescript
interface ActivityProgressTimelineProps {
  activityId: string
  updates: Progress[]
  isLoading?: boolean
  error?: Error | null
  onRefresh?: () => void
}

// Displays:
// - Timestamp
// - Description
// - Status change
// - Associated evidence
// - Review feedback
// - Chronological ordering (newest first)

// States:
// - Loading: skeleton elements
// - Empty: "No progress updates"
// - Error: error message with retry
// - Loaded: full timeline
```

#### ProgressUpdateForm

```typescript
interface ProgressUpdateFormProps {
  activityId: string
  onSuccess?: () => void
  onError?: (error: Error) => void
}

// Form Fields:
// - Description (required, textarea)
// - Status (select: in_progress, completed, needs_revision)
// - Evidence IDs (optional, multi-select)
// - Hours Spent (optional, number)
// - Notes (optional, textarea)

// Validation:
// - Description not empty
// - At least 5 characters
// - Status must be valid

// Features:
// - Loading state during submission
// - Error messages
// - Success confirmation
// - Duplicate submission prevention
```

#### EvidenceDisplay

```typescript
interface EvidenceDisplayProps {
  evidence: Evidence[]
  isLoading?: boolean
  inline?: boolean  // For timeline display
}

// Displays:
// - File previews (images as thumbnails)
// - File names and types
// - Upload timestamps
// - File sizes
// - Download links

// Supports:
// - Images: thumbnail preview
// - Documents: file icon + name
// - Videos: thumbnail or icon
```

---

## 3. Data Flow

### Flow 1: Load My Activities

```
User navigates to /member/activities
         ↓
useMemberActivities(userId) triggered
         ↓
React Query checks cache (30s stale time)
         ↓
Cache miss or stale → GET /member/activities?status=...&skip=0&limit=10
         ↓
Backend returns paginated activities with latest progress
         ↓
React Query caches result
         ↓
Component receives data
         ↓
MemberActivitiesPage renders list with pagination controls
         ↓
User clicks activity
         ↓
Navigate to /member/activities/:id
```

### Flow 2: View Activity Details with Progress

```
User navigates to /member/activities/:id
         ↓
useActivityDetail(activityId) + useActivityProgress(activityId)
         ↓
Parallel requests:
  - GET /activities/:id → full activity data
  - GET /activities/:id/progress → progress history
         ↓
Results cached (30s stale time)
         ↓
MemberActivityDetailPage renders:
  - Activity info section
  - Progress timeline (ActivityProgressTimeline component)
  - Action buttons (based on status)
         ↓
Timeline displays all progress updates chronologically
         ↓
Evidence shown inline with updates
         ↓
Review feedback shown separately
```

### Flow 3: Start Activity

```
User clicks "Start Activity" button
         ↓
Confirm dialog shown
         ↓
User confirms
         ↓
useStartActivity mutation triggered
         ↓
POST /assignments/:id/start { }
         ↓
Backend validates and transitions status
         ↓
Backend returns updated assignment
         ↓
React Query invalidates:
  - useMemberActivities (activity list)
  - useActivityProgress (detail)
  - useActivityDetail (detail)
         ↓
Page refetches and displays new state
         ↓
Success message shown to user
         ↓
Action buttons updated (no more start, abandon disabled)
```

### Flow 4: Submit Progress Update

```
User clicks "Add Progress Update"
         ↓
ProgressUpdateForm displayed
         ↓
User fills form and submits
         ↓
Frontend validates:
  - Description not empty
  - Status valid
  - No duplicate (5s throttle)
         ↓
useSubmitProgressUpdate mutation triggered
         ↓
POST /activities/:id/progress {
  status, description, evidence_ids, hours_spent, notes
}
         ↓
Backend validates and creates update
         ↓
Backend returns created progress record
         ↓
React Query invalidates useActivityProgress
         ↓
Timeline refetches and new update displayed
         ↓
Form cleared, success message shown
         ↓
User sees new update at top of timeline
```

### Flow 5: View Activity History

```
User navigates to /member/history
         ↓
useActivityHistory(userId, filters) triggered
         ↓
GET /activity/:user_id?skip=0&limit=20&category=...&date_range=...
         ↓
Backend returns activity history items
         ↓
React Query caches result
         ↓
MemberActivityHistoryPage renders:
  - Chronological list of activities
  - Pagination controls
  - Filter controls
         ↓
User applies filters
         ↓
useActivityHistory re-triggered with new filters
         ↓
New request with updated parameters
         ↓
Results updated in UI
```

---

## 4. Service Layer Design

### Extended activity-management-service

```typescript
/**
 * GET /activities/:id/progress
 * Get all progress updates for an activity
 */
async getActivityProgress(activityId: string): Promise<Progress> {
  const { data } = await api.get<Progress>(
    `/activities/${activityId}/progress`
  )
  return data
}

/**
 * POST /activities/:id/progress
 * Submit a new progress update
 */
async submitProgressUpdate(
  activityId: string,
  payload: ProgressUpdatePayload
): Promise<Progress> {
  const { data } = await api.post<Progress>(
    `/activities/${activityId}/progress`,
    payload
  )
  return data
}

/**
 * POST /assignments/:id/start
 * Member starts an assigned activity
 */
async startActivity(assignmentId: string): Promise<Assignment> {
  const { data } = await api.post<Assignment>(
    `/assignments/${assignmentId}/start`,
    {}
  )
  return data
}

/**
 * GET /activity/:user_id
 * Get member's complete activity history
 */
async getActivityHistory(
  userId: string,
  filters?: ActivityHistoryFilters
): Promise<ActivityHistoryResponse> {
  const { data } = await api.get<ActivityHistoryResponse>(
    `/activity/${userId}`,
    { params: filters }
  )
  return data
}
```

### Existing Methods (Reused)

```typescript
// From Milestone 13
getMemberAssignments(userId: string, filters?)
getActivityDetail(activityId: string)
memberAcceptAssignment(assignmentId: string)
memberDeclineAssignment(assignmentId: string)

// From Milestone 12
getActivity(activityId: string)
getActivityEvidence(activityId: string)
getActivityReviews(activityId: string)
```

---

## 5. React Query Strategy

### Hook Pattern

```typescript
// Query Hook Pattern
export function useMemberActivities(userId: string, filters?: ActivityFilters) {
  return useQuery({
    queryKey: ['member-activities', userId, filters],
    queryFn: () => activityManagementService.getMemberAssignments(userId, filters),
    staleTime: 30_000, // 30 seconds
    gcTime: 5 * 60_000, // 5 minutes (formerly cacheTime)
    retry: 2,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30_000),
  })
}

// Mutation Hook Pattern
export function useStartActivity(assignmentId: string) {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: () => activityManagementService.startActivity(assignmentId),
    onSuccess: (data) => {
      // Invalidate related queries
      queryClient.invalidateQueries({ 
        queryKey: ['member-activities'] 
      })
      queryClient.invalidateQueries({ 
        queryKey: ['activity-detail', data.activity_id] 
      })
      queryClient.invalidateQueries({ 
        queryKey: ['activity-progress', data.activity_id] 
      })
    },
    onError: (error) => {
      // Error handling in hook or component
      console.error('Failed to start activity', error)
    }
  })
}
```

### Cache Invalidation Strategy

```typescript
// On activity start:
queryClient.invalidateQueries({ queryKey: ['member-activities'] })
queryClient.invalidateQueries({ queryKey: ['activity-detail'] })

// On progress update:
queryClient.invalidateQueries({ queryKey: ['activity-progress'] })

// On status change:
queryClient.invalidateQueries({ queryKey: ['member-activities'] })
queryClient.invalidateQueries({ queryKey: ['activity-detail'] })
```

### Stale Time Configuration

```typescript
// Short stale time for user-initiated actions
Query Stale Time: 30 seconds
Garbage Collection: 5 minutes

// Rationale:
// - Members need timely visibility of changes
// - Reduces unnecessary refetches
// - Preserves UX responsiveness
// - Automatic refresh on page refocus
```

---

## 6. Error Handling

### Error Categories

```typescript
// API Errors
- 400 Bad Request: Invalid input validation
- 401 Unauthorized: Not authenticated
- 403 Forbidden: No permission for action
- 404 Not Found: Activity or assignment doesn't exist
- 409 Conflict: Status conflict (already started)
- 500 Server Error: Backend failure

// Client Errors
- Network timeout
- React Query mutation failure
- Form validation error
- Duplicate submission

// Recovery Strategies
- Automatic retry (2 attempts with exponential backoff)
- User-triggered retry button
- Error message with context
- Preserve form data on error
```

### Error Display

```typescript
// Progress Update Error
"Failed to submit progress update: [error reason]"
+ Retry button
+ Keep form data

// Start Activity Error
"Failed to start activity: [error reason]"
+ Retry button
+ Try again later

// Load Activities Error
"Failed to load your activities: [error reason]"
+ Retry button
+ Contact support link

// Generic Error
Use normalizeApiError(error) from api.ts
Display user-friendly message
Include retry mechanism
```

---

## 7. UI/UX Considerations

### Loading States

```typescript
// My Activities Page Loading
- Skeleton cards showing 3 placeholder activities
- Skeleton pagination controls
- Animated shimmer effect

// Activity Detail Loading
- Skeleton activity info
- Skeleton timeline placeholders
- Skeleton progress form

// Timeline Loading
- Multiple skeleton entries
- Skeleton evidence placeholders

// Form Submission Loading
- Disabled submit button
- Loading spinner on button
- Disable other interactions
```

### Empty States

```typescript
// No Activities
"You don't have any assigned activities yet."
+ [Browse activities] link (if applicable)

// No Progress Updates
"No progress updates yet."
+ [Add progress update] button

// No Activity History
"Your activity history will appear here once you complete activities."

// Empty Search Results
"No activities match your filters."
+ [Clear filters] button
```

### Error States

```typescript
// Load Error
[Error icon] "Failed to load activities"
+ "Try refreshing the page or contact support"
+ [Retry] button

// Action Error
[Error icon] "Failed to start activity"
+ "This activity might have been cancelled"
+ [Try again] button
```

### Responsive Design

```typescript
// Mobile (320px - 640px)
- Single column layout
- Large touch targets
- Full-width forms
- Bottom sheet modals

// Tablet (640px - 1024px)
- Two column layout
- Cards with spacing
- Sidebar navigation

// Desktop (1024px+)
- Three column layout
- Multi-card layouts
- Full sidebar
```

### Accessibility

```typescript
// ARIA Labels
<button aria-label="Start this activity">
  Start Activity
</button>

// Semantic HTML
<main>, <section>, <article>, <header>, <footer>

// Focus Management
- Clear focus indicators
- Logical tab order
- Trap focus in modals

// Color Contrast
- Status indicators + text labels
- Error messages with icon + text
- Icons + text descriptions
```

---

## 8. Implementation Notes

### File Structure

```
src/
├── pages/
│   └── member/
│       ├── MemberActivitiesPage.tsx
│       ├── MemberActivityDetailPage.tsx
│       ├── MemberActivityHistoryPage.tsx
│       └── index.ts (exports)
├── components/
│   ├── activities/
│   │   ├── ActivityProgressTimeline.tsx
│   │   ├── ProgressUpdateForm.tsx
│   │   ├── EvidenceDisplay.tsx
│   │   └── index.ts
│   └── ...
├── hooks/
│   ├── use-member-activities.ts (new)
│   ├── use-activity-progress.ts (new)
│   ├── use-activity-history.ts (new)
│   ├── use-start-activity.ts (new)
│   ├── use-submit-progress-update.ts (new)
│   └── index.ts (updated exports)
├── services/
│   └── activity-management-service.ts (extend)
└── types/
    └── activity.ts (new types)
```

### Type Definitions

```typescript
// New types to add to activity.ts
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

### API Integration

```typescript
// Reuse existing API patterns
import { api } from '@/lib/api'
import { normalizeApiError } from '@/lib/api'

// All requests go through centralized api client
// Error normalization handled automatically
// Authorization headers added automatically
```

### Testing Strategy

```typescript
// Unit Tests
- Component snapshot tests
- Hook tests with React Testing Library
- Service method tests

// Integration Tests
- Page render tests
- User interaction flows
- Form submission workflows

// E2E Tests
- Complete member workflows
- Activity browsing and details
- Progress tracking workflows
```

### Browser Support

```typescript
// Target browsers
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

// Polyfills
- Use modern APIs (no polyfills needed for target)
- Graceful degradation where applicable
```

---

## Summary

Milestone 14 extends the member experience with comprehensive activity tracking and history. The architecture reuses established patterns from Milestone 13, maintains strict TypeScript compliance, leverages React Query for efficient data management, and provides professional UI with proper loading, error, and empty states.

All components are built with accessibility in mind, responsive design is prioritized, and error handling follows established patterns.

---

**Document Version**: 1.0  
**Status**: ✅ Ready for Implementation  
**Last Updated**: August 2, 2026
