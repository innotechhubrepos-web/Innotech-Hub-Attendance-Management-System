# Implementation Plan: Milestone 14 Member Activities & Progress Tracking

**Version**: 1.0  
**Status**: Ready  
**Date**: August 2, 2026  
**Total Tasks**: 18  

---

## Overview

This task list provides 18 actionable implementation tasks organized in 5 phases. Each task includes clear objectives and success criteria. All tasks depend on completion of the previous task in sequence.

---

## Tasks

### Phase 1: Service Layer & Hooks

- [x] 1. Extend Activity Management Service with Progress Methods (Requirements 3, 4, 5, 6; Design 4)
- [x] 2. Create React Query Hooks for Activity Operations (Requirements 1, 2, 5, 6; Design 5)
- [x] 3. Create React Query Mutation Hooks (Requirements 3, 4; Design 5)

### Phase 2: Pages & Workflows

- [x] 4. Create My Activities Page (Requirements 1; Design 2)
- [x] 5. Create Member Activity Details Page (Requirements 2, 3, 4; Design 2)
- [x] 6. Implement Activity Start Workflow (Requirements 3; Design 3)
- [x] 7. Implement Progress Update Form (Requirements 4; Design 2)
- [x] 8. Phase 2 Checkpoint - Verify Pages Work (All Phase 2)

### Phase 3: Reusable Components

- [x] 9. Create Activity Progress Timeline Component (Requirements 5; Design 2)
- [x] 10. Create Evidence Display Component (Requirements 2, 5; Design 2)
- [x] 11. Create Progress History Display Component (Requirements 5; Design 2)

### Phase 4: Member Activity History

- [x] 12. Create Member Activity History Page (Requirements 6; Design 2)
- [x] 13. Integrate Activity History API Endpoint (Requirements 6; Design 3)
- [x] 14. Phase 4 Checkpoint - Verify History Works (Requirements 6; Design 2)

### Phase 5: Routing & Verification

- [x] 15. Add Routes for New Pages (Requirements 1, 2, 6; Design 2)
- [x] 16. Update Navigation and Links (All Requirements; Design 7)
- [x] 17. Final Build & Type Check (All Requirements; Design 8)
- [x] 18. Final Checkpoint - Verification Complete (All Requirements; All Design)

---

## Task Dependency Graph

```json
{
  "waves": [
    {
      "wave": 1,
      "tasks": [1, 2, 3],
      "description": "Phase 1: Service Layer & Hooks"
    },
    {
      "wave": 2,
      "tasks": [4, 5, 6, 7, 8],
      "description": "Phase 2: Pages & Workflows"
    },
    {
      "wave": 3,
      "tasks": [9, 10, 11],
      "description": "Phase 3: Reusable Components"
    },
    {
      "wave": 4,
      "tasks": [12, 13, 14],
      "description": "Phase 4: Member Activity History"
    },
    {
      "wave": 5,
      "tasks": [15, 16, 17, 18],
      "description": "Phase 5: Routing & Verification"
    }
  ]
}
```

---

## Task Details

**Task 1**: Add getActivityProgress, submitProgressUpdate, startActivity, getActivityHistory methods to activity-management-service.ts. Verify with `npm run type-check`.

**Task 2**: Create use-member-activities.ts, use-activity-progress.ts, use-activity-history.ts query hooks with 30s stale time and 5min GC. Export from hooks/index.ts.

**Task 3**: Create use-start-activity.ts and use-submit-progress-update.ts mutation hooks with proper cache invalidation. Export from hooks/index.ts.

**Task 4**: Create MemberActivitiesPage.tsx with activity list, pagination (10/page), status filtering, loading/empty/error states, responsive design.

**Task 5**: Create MemberActivityDetailPage.tsx with full activity details, progress timeline component, evidence display, feedback section, action buttons based on status.

**Task 6**: Add start button to activity detail page with confirmation dialog, useStartActivity mutation call, success/error messages, status update, disable unsupported actions.

**Task 7**: Create ProgressUpdateForm component with description, status, evidence IDs, hours spent, notes fields. Validate, prevent duplicates (5s throttle), show loading state.

**Task 8**: Run type-check, lint, verify all pages load and workflows function. Manual testing of all Phase 2 features.

**Task 9**: Create ActivityProgressTimeline component displaying progress updates chronologically (newest first), timestamp, description, status, evidence, with loading/empty/error states.

**Task 10**: Create EvidenceDisplay component showing evidence with thumbnails for images, file icons, metadata (name, type, size, date), download links, inline mode for timeline.

**Task 11**: Create ProgressHistoryDisplay component for single timeline entry showing author, timestamp, description, status, evidence, review feedback, metadata.

**Task 12**: Create MemberActivityHistoryPage.tsx with chronological activity list, pagination (20/page), category and date filtering, loading/empty/error states, responsive layout.

**Task 13**: Verify GET /activity/{user_id} endpoint works with skip/limit pagination and category/date_range filters. Ensure useActivityHistory hook fetches correctly.

**Task 14**: Run type-check, lint, verify history page loads, activities display in correct order, pagination/filtering work, states display. Manual testing.

**Task 15**: Add routes /member/activities, /member/activities/:id, /member/history. Update route guards, export pages from pages/member/index.ts.

**Task 16**: Add navigation links for "My Activities" and "Activity History" in member navigation menu. Verify responsive and accessible (ARIA labels).

**Task 17**: Run type-check, lint, build. Verify 0 TS errors, 0 ESLint errors, build succeeds, no warnings.

**Task 18**: Verify all 6 requirements implemented, all 18 tasks completed, build succeeds, pages accessible, workflows functional, states display, responsive design works, no regressions, type-safe, error handling complete.

---

## Notes

- All tasks must follow TypeScript strict mode
- React Query cache invalidation patterns must be consistent
- Error messages must be user-friendly and actionable
- Loading states must use skeleton components
- All pages must be responsive on mobile (320px+)
- All components must be reusable and well-documented
- Write tests for all new components and hooks
- Reference requirements.md for detailed acceptance criteria
- Reference design.md for architectural patterns and implementation guidance

---

**Document Version**: 1.0  
**Status**: ✅ Ready for Implementation  
**Last Updated**: August 2, 2026
