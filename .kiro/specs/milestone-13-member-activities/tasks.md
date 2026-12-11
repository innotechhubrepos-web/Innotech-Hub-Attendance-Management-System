# Milestone 13 — Member Activity Features: Implementation Tasks

---

## Phase 1: Service Layer & Hooks (Backend Integration)

### Task 1: Extend Activity Management Service - Assignment Operations
**Priority**: Critical  
**Type**: Implementation  
**Depends On**: Milestone 12 complete

Extend `src/services/activity-management-service.ts` with new assignment methods:

**Methods to add**:
- `assignMultipleVolunteers(activityId, userIds, options)` - Bulk assign members
- `memberAcceptAssignment(assignmentId)` - Member accepts assignment
- `memberDeclineAssignment(assignmentId)` - Member declines assignment
- `getAssignmentConflicts(activityId, userId)` - Check for conflicts

**Implementation Details**:
- All methods use centralized API client
- Proper error handling and normalization
- TypeScript strict mode compliance
- JSDoc documentation for each method

**Success Criteria**:
- [ ] All 4 methods implemented
- [ ] Type-safe request/response types
- [ ] Proper error handling
- [ ] Build succeeds (0 TypeScript errors)
- [ ] No unused code

---

### Task 2: Create Member Assignment Query Hook
**Priority**: High  
**Type**: Implementation  
**Depends On**: Task 1 complete

Create query hooks in `src/hooks/use-activity-management.ts` for fetching member assignments:

**Hooks to add**:
- `useMemberAssignments(userId, filters)` - List member's assignments
- `useMemberAssignment(assignmentId)` - Get single assignment

**Implementation Details**:
- Use TanStack Query for caching
- Proper dependency array handling
- Loading/error/success states
- Query key factory pattern
- 30-second stale time

**Success Criteria**:
- [ ] Both hooks implemented
- [ ] Proper caching strategy
- [ ] No stale UI issues
- [ ] Type-safe queries
- [ ] ESLint passes

---

### Task 3: Create Assignment Mutation Hooks
**Priority**: High  
**Type**: Implementation  
**Depends On**: Task 2 complete

Create mutation hooks in `src/hooks/use-activity-management.ts` for assignment operations:

**Hooks to add**:
- `useAcceptAssignment(assignmentId)` - Accept assignment mutation
- `useDeclineAssignment(assignmentId)` - Decline assignment mutation
- `useAssignMultiple(activityId)` - Bulk assignment mutation
- `useCheckAssignmentConflicts(activityId, userId)` - Conflict check

**Implementation Details**:
- Optimistic updates where appropriate
- Proper cache invalidation
- Error handling with rollback
- Loading states (isPending)
- Duplicate request prevention

**Success Criteria**:
- [ ] All 4 mutations implemented
- [ ] Optimistic updates working
- [ ] Cache invalidation correct
- [ ] Error recovery working
- [ ] No duplicate mutations

---

## Phase 2: Admin Enhancement (Bulk Assignment)

### Task 4: Add Bulk Assignment Form to Admin Activity Detail
**Priority**: High  
**Type**: Implementation  
**Depends On**: Task 3 complete

Enhance `src/pages/admin/AdminActivityDetailPage.tsx` with bulk assignment feature:

**Changes**:
- Add "Assign Members" button in detail page header
- Create modal/form for bulk selection
- Show current assignments (exclude already assigned)
- Multi-select UI for members
- Conflict preview before assignment
- Submit and confirmation

**Implementation Details**:
- Form validation (at least 1 member selected)
- Disable already-assigned members
- Show conflict warnings
- Confirmation dialog before bulk assign
- Success notification after
- List refresh after assignment

**Success Criteria**:
- [ ] Form displays correctly
- [ ] Can select multiple members
- [ ] Conflicts detected before submit
- [ ] Bulk assignment creates individual records
- [ ] All members notified
- [ ] List refreshes after assignment

---

### Task 5: Add Conflict Detection UI
**Priority**: High  
**Type**: Implementation  
**Depends On**: Task 4 complete

Add conflict preview in assignment form:

**Features**:
- Show members already assigned
- Show date/time conflicts (if applicable)
- Show activity status conflicts
- Disable conflicted members in selection
- Show warning messages

**Implementation Details**:
- Call `useCheckAssignmentConflicts()` for each selected member
- Display conflicts before form submission
- Real-time conflict checking as selection changes
- Clear, actionable error messages

**Success Criteria**:
- [ ] Conflicts displayed in real-time
- [ ] Members disabled if conflict exists
- [ ] Can override warnings (admin decision)
- [ ] Clear explanations provided
- [ ] UX intuitive

---

## Phase 3: Member Pages (Frontend UI)

### Task 6: Create Member Activity List Page
**Priority**: High  
**Type**: Implementation  
**Depends On**: Task 2 complete

Create `src/pages/member/MemberActivityPage.tsx` - List of published activities:

**Features**:
- Display published activities (filter on list)
- Search by title/description
- Filter by category, priority, event
- Pagination (10 items/page)
- Activity cards show: title, category, priority, due date, available slots
- "View Details" link for each activity
- Empty state when no activities

**Components Used**:
- AdminActivityPage as template/reference
- Reuse filter UI components
- Reuse pagination logic
- Customize for member role

**Success Criteria**:
- [ ] Displays published activities only
- [ ] Filters work (category, priority)
- [ ] Search functional
- [ ] Cards display key info
- [ ] Pagination working
- [ ] Loading/empty/error states

---

### Task 7: Create Member Activity Detail Page
**Priority**: High  
**Type**: Implementation  
**Depends On**: Task 6 complete

Create `src/pages/member/MemberActivityDetailPage.tsx` - Activity details from member view:

**Features**:
- Display activity information (full details)
- Show member's assignment status (if assigned)
- Quick actions for assignment (Accept/Decline/View My Progress)
- Evidence submission section (if assigned and active)
- Activity timeline/progress
- Join/Apply button (if not assigned)
- Assignment history

**Implementation Details**:
- Use `useActivity()` hook for activity data
- Use `useMemberAssignment()` if assigned
- Show/hide actions based on assignment status
- Evidence submission form for assigned members

**Success Criteria**:
- [ ] Full activity details display
- [ ] Assignment status shown
- [ ] Actions appropriate to status
- [ ] Evidence submission works
- [ ] All UI states correct
- [ ] Navigation works

---

### Task 8: Create Member Activity Dashboard Page
**Priority**: High  
**Type**: Implementation  
**Depends On**: Task 7 complete

Create `src/pages/member/MemberActivityDashboardPage.tsx` - Member's assignment dashboard:

**Features**:
- List of all member's assignments (pending, accepted, in progress, completed)
- Filter by status
- Quick stats (Total, Pending, Accepted, Completed)
- Assignment cards show: activity title, status, due date, progress
- Quick actions (Accept/Decline/View Details)
- Due date warnings (overdue in red, due soon in yellow)
- Empty state when no assignments

**Implementation Details**:
- Use `useMemberAssignments(userId)` hook
- Status filter local state
- Color-code by due date/status
- Link each assignment to detail page
- Mutations for accept/decline via quick actions

**Success Criteria**:
- [ ] Dashboard displays all assignments
- [ ] Status filter works
- [ ] Quick stats accurate
- [ ] Due date color-coding works
- [ ] Quick actions functional
- [ ] Loading/empty states

---

### Task 9: Create Member Assignment Detail Page
**Priority**: Medium  
**Type**: Implementation  
**Depends On**: Task 8 complete

Create `src/pages/member/MemberAssignmentDetailPage.tsx` - Detailed assignment view:

**Features**:
- Assignment information (assigned date, due date, hours)
- Activity title and link
- Assignment status with change buttons (if applicable)
- Evidence submission section
- Submitted evidence list
- Progress tracking
- Admin notes

**Implementation Details**:
- Use `useMemberAssignment(assignmentId)` for data
- Show accept/decline buttons only for pending
- Evidence upload form
- Evidence list with timestamps
- Progress bar if activity has progress tracking

**Success Criteria**:
- [ ] All assignment data displayed
- [ ] Accept/Decline buttons work
- [ ] Evidence submission functional
- [ ] Evidence list accurate
- [ ] Progress displayed correctly

---

## Phase 4: Routing & Navigation

### Task 10: Add Member Activity Routes
**Priority**: High  
**Type**: Implementation  
**Depends On**: Task 9 complete

Update `src/routes/AppRoutes.tsx` with new member routes:

**Routes to add**:
- `GET /member/activities` → `MemberActivityPage`
- `GET /member/activities/:id` → `MemberActivityDetailPage`
- `GET /member/dashboard` → `MemberActivityDashboardPage`
- `GET /member/assignments/:id` → `MemberAssignmentDetailPage`

**Implementation Details**:
- Wrap in `<ProtectedRoute>` (authentication required)
- Do NOT wrap in `<RoleRoute>` (all authenticated members can access)
- Admins can also access member routes to see member perspective

**Success Criteria**:
- [ ] All routes defined
- [ ] Routes protected (auth required)
- [ ] Routes not role-restricted (members can see)
- [ ] Navigation works between routes
- [ ] URL parameters passed correctly

---

### Task 11: Add Navigation Links to Member Sidebar
**Priority**: Medium  
**Type**: Implementation  
**Depends On**: Task 10 complete

Update navigation to include member activity links:

**Changes**:
- Add "Activities" link to member sidebar (not admin-only)
- Add "My Dashboard" link to member sidebar
- Add "My Assignments" link to member sidebar
- Update header navigation if applicable

**Implementation Details**:
- Update existing navigation component
- Links visible to all authenticated members
- Navigation accessible from all pages
- Active link highlighting

**Success Criteria**:
- [ ] Navigation links visible
- [ ] Links work correctly
- [ ] Active state shows correctly
- [ ] Mobile-friendly

---

## Phase 5: Integration & Testing

### Task 12: Add Type Definitions for New Concepts
**Priority**: Medium  
**Type**: Implementation  
**Depends On**: Task 1 complete

Update `src/types/activity.ts` if needed:

**New Types**:
- `MemberAssignmentView` - Assignment from member perspective
- `AssignmentConflict` - Conflict information
- `BulkAssignmentRequest` - Bulk assignment payload
- `AssignmentFilters` - Filters for member assignments

**Implementation Details**:
- Extend existing types
- Maintain backward compatibility
- Full TypeScript documentation
- No `any` types

**Success Criteria**:
- [ ] All new types defined
- [ ] Backward compatible
- [ ] Well-documented
- [ ] Type-safe throughout

---

### Task 13: Create Utility Functions for Member Assignments
**Priority**: Medium  
**Type**: Implementation  
**Depends On**: Task 12 complete

Extend `src/lib/activity-utils.ts` with member-specific helpers:

**Functions to add**:
- `getAssignmentStatusLabel(status)` - Status display text
- `getAssignmentStatusColor(status)` - Status color for badges
- `canAcceptAssignment(assignment)` - Check if can accept
- `canDeclineAssignment(assignment)` - Check if can decline
- `isAssignmentOverdue(assignment)` - Check if overdue
- `isAssignmentDueSoon(assignment, days)` - Check if due soon
- `formatAssignmentTimeline(assignment)` - Human-readable timeline
- `calculateAssignmentProgress(assignment, activity)` - Progress %

**Implementation Details**:
- Reuse color/label patterns from admin code
- Add helper logic for member-specific checks
- Well-documented with examples

**Success Criteria**:
- [ ] All functions implemented
- [ ] Consistent with existing patterns
- [ ] Well-tested
- [ ] No hardcoded values

---

### Task 14: Run Full Test Suite & Verify Coverage
**Priority**: High  
**Type**: Verification  
**Depends On**: All tasks complete

Execute comprehensive testing:

**Tests to run**:
- `npm run build` - Build succeeds
- `npm run test -- --run` - All tests pass
- `npm run lint` - 0 ESLint errors
- `npm run type-check` - 0 TypeScript errors

**Coverage requirements**:
- [ ] New service methods tested
- [ ] New hooks tested
- [ ] New pages tested
- [ ] New utility functions tested
- [ ] Integration tests pass

**Success Criteria**:
- [ ] Build succeeds
- [ ] Tests pass (target: 250+/250 if new tests)
- [ ] No ESLint errors
- [ ] No TypeScript errors
- [ ] No warnings (except expected)

---

### Task 15: Cross-Check Implementation with Documentation
**Priority**: High  
**Type**: Verification  
**Depends On**: Task 14 complete

Verify implementation matches requirements:

**Verification**:
- [ ] All 10 requirements implemented
- [ ] Individual assignment works
- [ ] Bulk assignment works
- [ ] Conflicts detected
- [ ] Late-joining works
- [ ] Notifications sent
- [ ] Permissions enforced
- [ ] Member dashboard complete
- [ ] Accept/Decline workflow works
- [ ] Evidence submission works

**Acceptance Criteria**:
- [ ] All test scenarios pass
- [ ] Documentation updated
- [ ] No gaps between spec and code
- [ ] Production-ready confirmed

---

## Summary

**Total Tasks**: 15  
**Phase 1 (Service & Hooks)**: Tasks 1-3  
**Phase 2 (Admin Enhancement)**: Tasks 4-5  
**Phase 3 (Member Pages)**: Tasks 6-9  
**Phase 4 (Routing)**: Tasks 10-11  
**Phase 5 (Integration)**: Tasks 12-15  

**Estimated Effort**: 2-3 days of development  
**Verification**: All tasks must pass before production deployment  

---

## Execution Instructions

1. Read `requirements.md` to understand all requirements
2. Execute tasks in order (dependencies enforced)
3. Each task builds on previous tasks
4. Run tests after each task
5. Verify no regressions in existing code
6. Complete all 15 tasks
7. Final verification pass
8. Production deployment

