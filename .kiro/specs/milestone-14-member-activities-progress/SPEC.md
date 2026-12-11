# Milestone 14 — Member Activities & Progress Tracking

**Status**: 🔧 Ready for Implementation  
**Phase**: Phase 4 (Member Experience Layer)  
**Version**: 1.0  
**Date**: August 2, 2026  

---

## Quick Start

This spec contains everything needed to implement Milestone 14. Start here:

1. **Read `requirements.md`** — Understand what needs to be built
2. **Read `design.md`** — Understand how to build it
3. **Review `tasks.md`** — Execute the 18 implementation tasks in order
4. **Run tests after each task** — Verify no regressions
5. **Complete all 18 tasks** — Full implementation
6. **Run final verification** — Confirm production readiness

---

## Overview

**Milestone 14** adds comprehensive progress tracking and activity history features for members.

### What's Being Built

- ✅ My Activities page (dashboard showing assigned activities)
- ✅ Activity Details page (with progress timeline)
- ✅ Activity Start workflow (state transitions)
- ✅ Progress update interface (submit progress information)
- ✅ Progress Timeline component (reusable history display)
- ✅ Activity History page (audit trail of all member activities)

### Key Features

| Feature | Scope | Notes |
|---------|-------|-------|
| My Activities | Member's assignments | Browse with status filtering |
| Activity Details | Full activity view | With progress timeline |
| Start Activity | Begin assigned work | Backend-confirmed state transition |
| Progress Updates | Track work progress | Member submits, prevents duplicates |
| Timeline Display | Chronological history | Shows updates, evidence, feedback |
| Activity History | Audit trail | All historical activity data |
| Status Management | Prevent invalid transitions | No unsupported abandon/self-switch |
| Evidence Display | Show submitted work | Rendered in timeline |

---

## Implementation Overview

### 5 Phases

**Phase 1: Service Layer & Hooks** (3 tasks)
- Extend activity management service with progress methods
- Create query hooks for activity history
- Create mutation hooks for progress updates and start activity

**Phase 2: Pages & Workflows** (5 tasks)
- My Activities page (browse own activities)
- Activity Details page (enhanced from M13)
- Activity Start workflow
- Progress update form
- Checkpoint and validation

**Phase 3: Reusable Components** (3 tasks)
- Activity Progress Timeline component
- Progress update history display
- Evidence display within timeline

**Phase 4: Member Activity History** (3 tasks)
- Member Activity History page
- Implement activity history endpoint integration
- Display with pagination and filtering

**Phase 5: Routing & Verification** (4 tasks)
- Add routes for new pages
- Update navigation
- Run final verification
- Checkpoint: all tests passing

---

## Architecture

### New Service Methods

```typescript
// Progress tracking
getActivityProgress(activityId: string)
submitProgressUpdate(activityId: string, update: ProgressUpdate)

// Start activity workflow
startActivity(assignmentId: string)

// Activity history
getActivityHistory(userId: string, filters?: ActivityHistoryFilters)
```

### New React Hooks

```typescript
// Activity browsing
useMemberActivities(userId, filters)
useActivityDetail(activityId)

// Progress operations
useActivityProgress(activityId)
useSubmitProgressUpdate(activityId)
useStartActivity(assignmentId)

// Activity history
useActivityHistory(userId, filters)
```

### New Pages

```typescript
MemberActivitiesPage           // My Activities (browse assigned)
MemberActivityDetailPage       // Activity detail with progress timeline
MemberActivityHistoryPage      // Historical activity log
```

### New Components

```typescript
ActivityProgressTimeline       // Reusable timeline display
ProgressUpdateForm            // Submit progress information
ProgressHistoryDisplay        // Timeline entries
EvidenceDisplay               // Evidence in timeline
```

### New Routes

```typescript
/member/activities            // My Activities page
/member/activities/:id        // Activity Detail page
/member/activities/:id/start  // Start Activity workflow
/member/history               // Activity History page
```

---

## Key Features

### 1. My Activities Page
- Browse member's assigned activities
- Filter by status (pending, accepted, in-progress, completed)
- Pagination support
- Shows: title, event, priority, status, latest update
- Loading, empty, and error states

### 2. Activity Details Page
- Full activity information
- Priority and status
- Submission requirements
- Progress timeline (all updates chronologically)
- Submitted evidence
- Review feedback
- Only show permitted actions based on status

### 3. Start Activity Workflow
- Confirm backend-validated state transition
- Display confirmed state to member
- Prevent unsupported abandon/self-reassignment
- Refresh state after success

### 4. Progress Updates
- Member enters progress information
- Validate required fields
- Submit through API
- Prevent duplicate submissions
- Display synchronization status
- Refresh timeline after success

### 5. Progress Timeline Component
- Reusable display of all updates
- Chronological ordering with timestamps
- Show descriptions and evidence
- Read-only historical entries
- Loading and empty states

### 6. Activity History
- Complete audit trail of member activities
- Chronological with timestamps
- Shows category, type, title, description
- Rendered metadata
- Pagination support
- Read-only view

---

## Data Model

```typescript
// Progress update
interface ProgressUpdate {
  activity_id: string
  status: 'in_progress' | 'completed' | 'needs_revision'
  description: string
  evidence_ids?: string[]
  hours_spent?: number
  notes?: string
}

// Activity history item
interface ActivityHistoryItem {
  id: string
  activity_id: string
  activity_title: string
  category: string
  activity_type: string
  description: string
  timestamp: string
  metadata: Record<string, unknown>
}
```

---

## Verification Requirements

### Test Scenarios

1. **My Activities Display**
   - Member views activities
   - Filter by status works
   - Pagination works
   - Loading state shown

2. **Activity Details**
   - Activity information displays
   - Progress timeline shows updates
   - Evidence displayed
   - Feedback visible

3. **Start Activity Workflow**
   - Member starts activity
   - Status transitions correctly
   - No unsupported actions shown after start

4. **Progress Updates**
   - Member submits progress
   - Timeline updates
   - Duplicate submissions prevented
   - Synchronization status shown

5. **Activity History**
   - Member views historical activities
   - Pagination works
   - Filtering works
   - All data displays correctly

### Quality Checklist

- ✅ Build succeeds (0 errors)
- ✅ All tests pass (250+/250)
- ✅ No TypeScript errors
- ✅ No ESLint errors
- ✅ Type-safe (no `any` types)
- ✅ Proper error handling
- ✅ Loading/empty/error states
- ✅ Professional UI
- ✅ Responsive design
- ✅ Accessible (semantic HTML, ARIA)

---

## Files to Read

**Understanding Requirements**:
- `requirements.md` - 6 detailed requirements with acceptance criteria

**Understanding Design**:
- `design.md` - Architecture, data flows, component structure

**Implementation Tasks**:
- `tasks.md` - 18 actionable tasks in order of dependency

---

## Key Decisions

### Architecture

1. **Extend Milestone 13 Service** — Build on existing patterns
2. **React Query Caching** — 30-second stale time with smart invalidation
3. **Timeline Component** — Reusable for both detail and history pages
4. **Backend-Driven State** — No client-side state transitions
5. **Activity History Endpoint** — Use documented `/activity/{user_id}` endpoint

### Data Model

- Progress updates tracked with timestamps
- Evidence linked to updates
- Timeline entries immutable (read-only after creation)
- Activity history for audit trail
- All timestamps in ISO-8601 format

### UI/UX

- Simple activity browsing with status filters
- Clear progress visibility in timeline
- Evidence displayed inline with updates
- History page shows complete audit trail
- Responsive design for all screen sizes

---

## Deployment

### Prerequisites
- ✅ Milestone 13 complete and deployed
- ✅ Backend progress tracking endpoints available
- ✅ Activity history endpoint available (`GET /activity/{user_id}`)
- ✅ Database supports progress tracking

### Steps
1. Complete all 18 tasks
2. Run full test suite
3. Verify no regressions from M13
4. Deploy to production
5. Verify routes accessible
6. Test workflows end-to-end

### Rollback
- Revert to Milestone 13
- No data migration needed
- Member pages won't load (graceful 404)

---

## Success Criteria

- ✅ All 6 requirements implemented
- ✅ All 18 tasks completed
- ✅ All 5 verification scenarios pass
- ✅ All quality checks pass
- ✅ Type-safe implementation
- ✅ Production-ready code
- ✅ Comprehensive documentation
- ✅ Zero breaking changes

---

## Timeline Estimate

- Phase 1 (Service & Hooks): 2-3 hours
- Phase 2 (Pages & Workflows): 3-4 hours
- Phase 3 (Components): 2-3 hours
- Phase 4 (History): 2-3 hours
- Phase 5 (Routing & Verification): 2-3 hours
- **Total**: 2-3 days of development

---

## What's NOT in This Milestone

- Advanced filtering and search
- Activity analytics and reporting
- Bulk progress operations
- Custom progress templates
- Workflow automation
- Progress notifications
- Export/download history

These are future enhancements.

---

## Next After This

**Milestone 15** will likely cover:
- Advanced Filtering & Search
- Activity Analytics & Reporting
- Member Notifications
- Admin Dashboard Enhancements

---

## Questions?

Refer to the detailed documents:
- **"What do I build?"** → See `requirements.md`
- **"How should I build it?"** → See `design.md`
- **"What's the implementation plan?"** → See `tasks.md`

All implementation guidance provided. Ready to start building!

---

## Document Structure

```
milestone-14-member-activities-progress/
├── SPEC.md                 ← You are here
├── requirements.md         ← 6 requirements with criteria
├── design.md              ← Architecture & design decisions
└── tasks.md               ← 18 implementation tasks
```

---

**Prepared By**: Kiro AI Agent  
**Status**: ✅ Ready for Implementation  
**Confidence**: High (builds on proven M13 patterns)  

Begin with Task 1 in `tasks.md` →
