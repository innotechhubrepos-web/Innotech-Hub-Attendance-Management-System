# Milestone 13 — Member Activity Features

**Status**: 🔧 Ready for Implementation  
**Phase**: Phase 3 (Activity Management Layer)  
**Version**: 1.0  
**Date**: July 29, 2026  

---

## Quick Start

This spec contains everything needed to implement Milestone 13. Start here:

1. **Read `requirements.md`** — Understand what needs to be built
2. **Read `design.md`** — Understand how to build it
3. **Review `tasks.md`** — Execute the 15 implementation tasks in order
4. **Run tests after each task** — Verify no regressions
5. **Complete all 15 tasks** — Full implementation
6. **Run final verification** — Confirm production readiness

---

## Overview

**Milestone 13** adds member-facing activity features to the Activity Management Layer.

### What's Being Built

- ✅ Member activity browsing and discovery
- ✅ Individual member assignment
- ✅ Bulk member assignment (admin feature)
- ✅ Conflict detection and prevention
- ✅ Member dashboard for assignments
- ✅ Assignment accept/decline workflow
- ✅ Late-joining capability
- ✅ Evidence submission from member view
- ✅ Notification integration
- ✅ Permission enforcement

### Key Features

| Feature | Scope | Admin | Member |
|---------|-------|-------|--------|
| Browse Activities | Published only | View/manage all | View available |
| Assign Members | Individual or bulk | ✅ Can assign | — |
| Conflict Detection | Prevent duplicates | ✅ Shows warnings | — |
| Accept/Decline | Assignment status | Can do for member | ✅ Can do own |
| Dashboard | My assignments | View member's | ✅ View own |
| Evidence Submission | Submit work evidence | Review/approve | ✅ Can submit |
| Late Join | Join in-progress | ✅ Can assign | Can join if assigned |
| Notifications | Assignment alerts | — | ✅ Receives |

---

## Implementation Overview

### 5 Phases

**Phase 1: Service & Hooks** (3 tasks)
- Extend assignment API methods
- Create query hooks
- Create mutation hooks

**Phase 2: Admin Enhancement** (2 tasks)
- Bulk assignment form
- Conflict detection UI

**Phase 3: Member Pages** (4 tasks)
- Activity list page
- Activity detail page
- Dashboard page
- Assignment detail page

**Phase 4: Routing** (2 tasks)
- Add new routes
- Add navigation links

**Phase 5: Integration** (4 tasks)
- Type definitions
- Utility functions
- Test suite
- Documentation

---

## Architecture

### New Service Methods

```typescript
assignMultipleVolunteers(activityId, userIds, options)
memberAcceptAssignment(assignmentId)
memberDeclineAssignment(assignmentId)
getAssignmentConflicts(activityId, userId)
```

### New React Hooks

```typescript
useMemberAssignments(userId, filters)
useMemberAssignment(assignmentId)
useAcceptAssignment(assignmentId)
useDeclineAssignment(assignmentId)
useAssignMultiple(activityId)
useCheckAssignmentConflicts(activityId, userId)
```

### New Pages

```typescript
MemberActivityPage           // Browse activities
MemberActivityDetailPage     // Activity detail + assignment
MemberActivityDashboardPage  // My assignments
MemberAssignmentDetailPage   // Assignment detail
```

### Enhanced Pages

```typescript
AdminActivityDetailPage      // Add bulk assignment form
```

### New Routes

```typescript
/member/activities           // Browse activities
/member/activities/:id       // Activity detail
/member/dashboard            // My assignments
/member/assignments/:id      // Assignment detail
```

---

## Verification Requirements

### Test Scenarios

1. **Individual Assignment**
   - Admin assigns member → member notified → member accepts

2. **Bulk Assignment**
   - Admin selects 5 members → all assigned → all notified

3. **Conflict Detection**
   - System prevents duplicate assignments
   - System prevents time conflicts
   - System prevents invalid statuses

4. **Late-Joining**
   - Member joins in_progress activity
   - Member gets partial assignment
   - Evidence submission still works

5. **Permissions**
   - Only admin can create assignments
   - Member can only accept/decline own
   - Member cannot see others' assignments

### Quality Checklist

- ✅ Build succeeds (0 errors)
- ✅ All tests pass (210+/210)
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
- `requirements.md` - 10 detailed requirements with acceptance criteria

**Understanding Design**:
- `design.md` - Architecture, data flows, component structure

**Implementation Tasks**:
- `tasks.md` - 15 actionable tasks in order of dependency

---

## Key Decisions

### Architecture

1. **Extend Milestone 12 Service** — Build on existing patterns
2. **React Query Caching** — 30-second stale time with smart invalidation
3. **Member-Specific Queries** — Separate hooks for member operations
4. **Backend-Driven Authorization** — API enforces permissions
5. **Conflict Detection** — Prevents invalid states upfront

### Data Model

- Assignment has status: pending → accepted/declined → completed
- Late-joining: assignment.start_date ≠ activity.start_date
- Evidence linked to assignment (not just activity)
- Notifications sent to member on assignment

### UI/UX

- Member sees published activities only
- Simple accept/decline workflow
- Dashboard shows all assignments with status
- Color-coded due dates (red=overdue, yellow=soon)
- Conflicts prevented with warnings

---

## Deployment

### Prerequisites
- ✅ Milestone 12 complete and deployed
- ✅ Backend assignment endpoints available
- ✅ Notification system available
- ✅ Database supports assignments

### Steps
1. Complete all 15 tasks
2. Run full test suite
3. Verify no regressions
4. Deploy to production
5. Verify routes accessible
6. Test workflows end-to-end

### Rollback
- Revert to Milestone 12
- No data migration needed
- Member pages won't load (graceful 404)

---

## Success Criteria

- ✅ All 10 requirements implemented
- ✅ All 15 tasks completed
- ✅ All 5 verification scenarios pass
- ✅ All quality checks pass
- ✅ Type-safe implementation
- ✅ Production-ready code
- ✅ Comprehensive documentation
- ✅ Zero breaking changes

---

## Timeline Estimate

- Phase 1 (Service & Hooks): 3-4 hours
- Phase 2 (Admin Enhancement): 2-3 hours
- Phase 3 (Member Pages): 4-5 hours
- Phase 4 (Routing): 1-2 hours
- Phase 5 (Integration): 2-3 hours
- **Total**: 2-3 days of development

---

## What's NOT in This Milestone

- Advanced scheduling/calendar view
- Recurring activities
- Activity templates marketplace
- Email digest of assignments
- Bulk evidence operations
- Custom workflows
- Activity analytics

These are future enhancements.

---

## Next After This

**Milestone 14** will likely cover:
- Activity Evidence Review Workflow
- Advanced Filtering & Search
- Volunteer Progress Reporting
- Activity Analytics & Reporting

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
milestone-13-member-activities/
├── SPEC.md                 ← You are here
├── requirements.md         ← 10 requirements with criteria
├── design.md              ← Architecture & design decisions
└── tasks.md               ← 15 implementation tasks
```

---

**Prepared By**: Kiro AI Agent  
**Status**: ✅ Ready for Implementation  
**Confidence**: High (builds on proven M12 patterns)  

Begin with Task 1 in `tasks.md` →

