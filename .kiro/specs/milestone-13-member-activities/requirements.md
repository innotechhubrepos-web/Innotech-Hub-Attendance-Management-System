# Milestone 13 — Member Activity Features

**Phase**: Phase 3  
**Scope**: Member-facing activity features for browsing, applying, and tracking activities  
**Dependencies**: Milestone 12 (Activity Foundation & Administration)  

---

## Overview

Milestone 13 extends the Activity Management Layer to provide member-facing features. Members can:
- Browse published activities
- Apply for or be assigned to activities
- Accept or decline assignments
- Track progress on assigned activities
- Submit evidence for activities
- View activity history

---

## Requirements

### 1. Member Activity Browsing

**Requirement**: Members can discover and view available activities.

**Details**:
- View list of published activities (not draft/cancelled/archived)
- Filter by category, priority, event (where applicable)
- Search by title and description
- View activity details (title, description, requirements, deadlines)
- See available slots (if activity has capacity)
- View estimated time commitment
- See activity status and progress

**Acceptance Criteria**:
- [ ] Member Activity List page displays published activities only
- [ ] Filters work (category, priority, event)
- [ ] Search functionality available (title, description)
- [ ] Activity cards show key information (title, category, priority, due date)
- [ ] Members cannot see admin-only actions
- [ ] Pagination available for large lists

---

### 2. Individual Activity Assignment

**Requirement**: Admin can assign individual members to activities, and members can view their assignments.

**Details**:
- Admin assigns one volunteer to an activity
- Member receives assignment notification
- Member can view assignment in their activity dashboard
- Assignment includes: due date, estimated hours, assignment notes
- Member can accept, decline, or mark complete

**Acceptance Criteria**:
- [ ] `assignVolunteer()` API method works for individual assignment
- [ ] Assignment status tracked (pending, accepted, declined, completed)
- [ ] Member receives notification when assigned
- [ ] Member can see assignments in dashboard
- [ ] No duplicate assignments (same member twice)
- [ ] Assignment prevents removal of assigned member from activity

---

### 3. Bulk Activity Assignment

**Requirement**: Admin can assign multiple volunteers to an activity at once.

**Details**:
- Admin selects multiple members
- All selected members assigned to same activity
- Each gets individual assignment record
- Conflict detection prevents duplicate assignments
- Notification sent to each assigned member
- Bulk assignment tracked in activity history

**Acceptance Criteria**:
- [ ] Bulk assignment form available in admin detail page
- [ ] Can select multiple members (checkboxes or multi-select)
- [ ] Creates individual Assignment for each member
- [ ] Detects conflicts (duplicate assignments)
- [ ] Notifies all assigned members
- [ ] Bulk action logged in activity history

---

### 4. Assignment Conflict Detection

**Requirement**: System prevents invalid assignment states.

**Details**:
- Prevent assigning same member twice to same activity
- Prevent assigning to activity outside their event registration (if event-scoped)
- Prevent assigning completed/cancelled activities
- Prevent assignment if member has conflicting assignment at same time
- Show conflict warnings to admin

**Acceptance Criteria**:
- [ ] API returns error if duplicate assignment attempted
- [ ] Form disables member if already assigned
- [ ] Conflict warnings shown before submission
- [ ] Conflict detection considers activity timeframes
- [ ] Cannot assign to archived/cancelled activities
- [ ] Error messages explain conflict reason

---

### 5. Late-Joining Member Workflow

**Requirement**: Members can join activities mid-way through.

**Details**:
- Activity shows "in_progress" status
- Member can join if activity allows it
- Member gets partial assignment (shortened timeline)
- Progress is adjusted (not from start)
- Evidence submission works normally
- Completion deadline adjusted to activity end

**Acceptance Criteria**:
- [ ] Can assign member to in_progress activity
- [ ] Join date recorded on assignment
- [ ] Start date may differ from activity start date
- [ ] Member can submit evidence even if joined late
- [ ] Progress tracking starts from join date
- [ ] Deadline remains activity's due date

---

### 6. Assignment Notification Navigation

**Requirement**: Members receive notifications when assigned and can navigate to the activity from the notification.

**Details**:
- Notification sent when assigned
- Notification includes activity title and due date
- Clicking notification navigates to activity detail page
- Activity detail shows member's assignment status
- Member can accept/decline from activity detail

**Acceptance Criteria**:
- [ ] Notification created when assignment made
- [ ] Notification includes activity info
- [ ] Notification has clickable link to activity
- [ ] Navigation works and shows correct activity
- [ ] Assignment status visible on detail page
- [ ] Accept/Decline actions available on detail page

---

### 7. Assignment Permissions

**Requirement**: Only authorized users can perform assignment operations.

**Details**:
- Only admins can create assignments
- Only assigned member can accept/decline (or admin can on their behalf)
- Only assigned member can submit evidence
- Only admins can mark complete
- Only admins can delete assignment
- Members cannot see other members' assignments (except activity count)

**Acceptance Criteria**:
- [ ] Create assignment restricted to admin (role check)
- [ ] Accept/decline restricted to assigned member or admin
- [ ] Evidence submission restricted to assigned member
- [ ] Mark complete restricted to admin
- [ ] Delete assignment restricted to admin
- [ ] Member cannot see other members' personal assignment data

---

### 8. Member Activity Dashboard

**Requirement**: Members have a dashboard showing their activity assignments and progress.

**Details**:
- List of assigned activities (pending, accepted, in progress, completed)
- Filter by status
- Quick actions (accept, decline, submit evidence, mark complete)
- Progress bar for each activity
- Due date warnings (overdue, due soon)
- View activity details from dashboard

**Acceptance Criteria**:
- [ ] Dashboard shows all member's assignments
- [ ] Status filter works (pending, accepted, etc.)
- [ ] Quick actions available from list
- [ ] Progress bars display accurately
- [ ] Due date color-coded (red=overdue, yellow=due soon)
- [ ] Can navigate to activity details

---

### 9. Activity Acceptance/Decline Workflow

**Requirement**: Members can accept or decline activity assignments.

**Details**:
- Assignment created in "pending" status
- Member can accept (status → "accepted")
- Member can decline (status → "declined")
- Declining frees up slot for other members
- Accepting confirms commitment
- History tracked

**Acceptance Criteria**:
- [ ] Accept button available for pending assignments
- [ ] Decline button available for pending assignments
- [ ] Accepting changes status to "accepted"
- [ ] Declining changes status to "declined"
- [ ] Declined assignments can be reassigned
- [ ] Action logged in activity history

---

### 10. Evidence Submission from Member View

**Requirement**: Members can submit evidence directly from their activity assignment view.

**Details**:
- Evidence submission form accessible from assignment detail
- File upload support (documents, photos, evidence)
- Description of evidence required
- Submission date tracked
- Evidence listed on assignment record

**Acceptance Criteria**:
- [ ] Evidence form available on member's activity detail
- [ ] File upload works (type validation)
- [ ] Description field required
- [ ] Submission creates Evidence record linked to assignment
- [ ] Evidence shows in activity detail under assignments
- [ ] Member can see their submitted evidence

---

## Technical Architecture

### Data Model

**New/Extended Types**:
- `Assignment` - Already defined in Milestone 12
- `MemberAssignment` - View of assignment from member perspective
- `AssignmentConflict` - Conflict detection result

### Service Layer

**New Methods** (extending activity-management-service.ts):
- `assignMultipleVolunteers(activityId, userIds, options)` - Bulk assignment
- `getAssignmentConflicts(activityId, userId)` - Check conflicts
- `memberAcceptAssignment(assignmentId)` - Accept assignment
- `memberDeclineAssignment(assignmentId)` - Decline assignment
- `getMemberAssignments(userId, filters)` - Get member's assignments
- `getAssignmentDetail(assignmentId)` - Get single assignment detail

### React Query Hooks

**New Hooks** (in use-activity-management.ts):
- `useMemberAssignments(userId, filters)` - Query hook
- `useMemberAssignment(assignmentId)` - Single assignment
- `useAcceptAssignment(assignmentId)` - Mutation
- `useDeclineAssignment(assignmentId)` - Mutation
- `useAssignMultiple(activityId)` - Bulk assignment mutation
- `useCheckAssignmentConflicts(activityId, userId)` - Conflict check

### Pages

**New Pages**:
- `MemberActivityPage.tsx` - List of available activities
- `MemberActivityDetailPage.tsx` - Activity detail + assignment status
- `MemberActivityDashboardPage.tsx` - Dashboard of member's assignments
- `MemberAssignmentDetailPage.tsx` - Detailed assignment view

**Updated Pages**:
- `AdminActivityDetailPage.tsx` - Add bulk assignment form

### Routes

**New Routes**:
- `GET /member/activities` - Available activities list
- `GET /member/activities/{id}` - Activity detail (member view)
- `GET /member/dashboard` - Member dashboard
- `GET /member/assignments` - Member's assignments
- `GET /member/assignments/{id}` - Assignment detail

---

## Verification Checklist

### Test Scenarios

**Individual Assignment**:
- [ ] Admin can assign one member to activity
- [ ] Assignment created with correct data
- [ ] Member notified
- [ ] Member can view in dashboard
- [ ] Member can accept/decline

**Bulk Assignment**:
- [ ] Admin can select multiple members
- [ ] All members assigned in one action
- [ ] Each gets individual assignment record
- [ ] All notified
- [ ] Conflicts detected and prevented

**Conflicts**:
- [ ] Duplicate assignment prevented
- [ ] Time conflict detection works
- [ ] Invalid status detection works
- [ ] Error messages clear

**Late-Joining**:
- [ ] Can assign to in_progress activity
- [ ] Assignment start date differs from activity start
- [ ] Progress calculated correctly
- [ ] Evidence submission works
- [ ] Deadline remains unchanged

**Notifications**:
- [ ] Notification sent when assigned
- [ ] Notification has activity info
- [ ] Click navigates to activity
- [ ] Activity shows assignment status

**Permissions**:
- [ ] Only admin can create assignment
- [ ] Member can accept/decline own assignment
- [ ] Member cannot see others' assignments
- [ ] Only admin can mark complete

---

## Success Criteria

✅ All 10 requirements implemented  
✅ All test scenarios pass  
✅ Permissions enforced correctly  
✅ No conflicts possible  
✅ Members informed of assignments  
✅ Navigation intuitive and working  
✅ Type-safe implementation (strict TypeScript)  
✅ Comprehensive error handling  
✅ Professional UI states (loading, empty, error)  
✅ 100% test coverage of new code  

---

## Acceptance Criteria

The milestone is complete when:

1. ✅ All member-facing pages functional
2. ✅ All assignment operations working (create, accept, decline)
3. ✅ Bulk assignment tested and verified
4. ✅ Conflict detection prevents invalid states
5. ✅ Notifications sent and navigable
6. ✅ Permissions enforced at API level
7. ✅ Tests passing (100% coverage of new code)
8. ✅ Type safety maintained (no `any` types)
9. ✅ Documentation complete
10. ✅ All verification tests pass

---

## Next Steps

1. Implement service layer methods (assignment operations)
2. Create React Query hooks (member-focused)
3. Build member-facing pages (list, detail, dashboard)
4. Implement bulk assignment admin feature
5. Add conflict detection
6. Integrate notifications
7. Implement permission checks
8. Write comprehensive tests
9. Verify against requirements
10. Deploy to production

