# Milestone 13 — Member Activity Features: Design Document

---

## System Architecture

### High-Level Flow

```
Member View (Frontend)
├── Discovers Activities (MemberActivityPage)
├── Views Activity Details (MemberActivityDetailPage)
└── Manages Assignments (MemberActivityDashboardPage)

Admin View (Enhanced)
├── Existing Admin Activity Detail (AdminActivityDetailPage)
├── Add Bulk Assignment Form
└── Add Conflict Detection

Backend APIs
├── Assignment CRUD (from M12)
├── Bulk Assignment Endpoint
├── Conflict Detection Endpoint
└── Member-specific Query Endpoints
```

---

## Data Flow

### Individual Assignment Flow

```
1. Admin Actions
   - Opens AdminActivityDetailPage
   - Clicks "Assign Member" button
   - Selects single member from dropdown
   - System checks for conflicts
   - Admin clicks "Assign"

2. Backend
   - Receives POST /activities/{id}/assignments
   - Validates: member exists, not already assigned, activity valid
   - Creates Assignment record (status: pending)
   - Sends notification to member
   - Returns Assignment record

3. Member Notification
   - Receives notification "Assigned to Activity X"
   - Notification includes activity title, due date
   - Clicking notification navigates to activity detail

4. Member Views Assignment
   - Opens MemberActivityDetailPage or MemberActivityDashboardPage
   - Sees assignment in "Pending" status
   - Can Accept or Decline
   - If Accept: Assignment status → "accepted"
   - If Decline: Assignment status → "declined", slot freed
```

### Bulk Assignment Flow

```
1. Admin Actions
   - Opens AdminActivityDetailPage
   - Clicks "Assign Multiple Members" button
   - Modal opens with member multi-select
   - Selects 5 members (example)
   - System checks conflicts for each member
   - Shows conflict warnings (if any)
   - Admin clicks "Assign All"

2. Backend
   - Receives POST /activities/{id}/assignments/bulk
   - For each member:
     - Check conflicts
     - Create Assignment record
     - Send notification
   - Returns { created: 5, failed: 0, errors: [] }

3. Members Notified
   - Each member gets individual notification
   - All navigate independently to view assignment
   - Each can accept/decline individually

4. Admin Sees Results
   - List updates immediately
   - Shows all 5 members now assigned
   - Status for each member visible
```

### Conflict Detection Flow

```
1. Conflict Types
   - Duplicate: Member already assigned to this activity
   - Time Conflict: Member assigned to activity at same time (if time-based)
   - Status Conflict: Activity not in assignable status (cancelled, archived)
   - Authority Conflict: Member not authorized for event-scoped activity

2. Detection Process
   - Admin selects member in assignment form
   - Frontend calls useCheckAssignmentConflicts(activityId, userId)
   - Hook calls backend: GET /activities/{id}/check-conflicts?user_id={userId}
   - Backend returns: { has_conflict: true, reason: "Already assigned", details: {...} }
   - Frontend displays warning and disables member in selection

3. Admin Options
   - Can see conflict explanation
   - Cannot override (for safety)
   - Must select different member
   - Or remove existing assignment first
```

---

## Data Model Extensions

### Assignment Status Transitions

```
       pending
      /      \
   accept  decline
    /          \
accepted      (removed)
   |
complete
   |
completed
```

### Member Assignment View

```
From Admin Perspective (AdminActivityDetailPage):
- Assignments list showing all assigned members
- Each assignment shows: member name, status, assigned date, hours
- Can edit individual assignments
- Can bulk assign multiple new members

From Member Perspective (MemberActivityPage/Dashboard):
- Assignments list showing member's own assignments
- Filtered by status (pending, accepted, completed)
- Quick actions (accept, decline, view details)
- Color-coded by due date (red=overdue, yellow=due soon)
```

---

## Component Architecture

### Member Pages Structure

```
MemberActivityPage (Browse Available Activities)
├── Header (Title, Search)
├── Filter Sidebar (Category, Priority, Event)
├── Activity List
│  └── ActivityCard (Title, Category, Priority, Due Date, Slots)
└── Pagination

MemberActivityDetailPage (View Activity + Assignment Status)
├── Activity Header (Title, Status, Category, Priority)
├── Activity Details (Description, Requirements, Due Date)
├── Assignment Status Card (if assigned)
│  ├── Status Badge (Pending/Accepted/etc)
│  ├── Quick Actions (Accept/Decline if pending)
│  └── Assignment Timeline (Assigned date, Due date)
├── Evidence Submission (if assigned and active)
│  ├── Evidence Upload Form
│  └── Evidence List
└── Assignment History

MemberActivityDashboardPage (My Assignments)
├── Header (Title, Status Filter)
├── Stats (Total, Pending, Accepted, Completed)
├── Assignment List
│  └── AssignmentCard (Activity Title, Status, Due Date, Progress)
│     ├── Due Date Warning (Color-coded)
│     └── Quick Actions
└── Pagination

MemberAssignmentDetailPage (Assignment Detail)
├── Assignment Header (Activity Title, Status)
├── Assignment Details
│  ├── Assigned Date
│  ├── Due Date
│  ├── Hours Estimated/Completed
│  └── Assignment Notes
├── Status Actions (Accept/Decline if pending)
├── Evidence Section
│  ├── Upload New Evidence
│  └── Submitted Evidence List
└── Activity Link (View Full Activity)
```

### Admin Enhancement Structure

```
AdminActivityDetailPage (Enhanced)
├── Existing Sections (unchanged)
├── New: Bulk Assignment Section
│  ├── "Assign Members" Button
│  ├── Modal: Bulk Member Selection
│  │  ├── Multi-select List (searchable)
│  │  ├── Conflict Warnings
│  │  ├── Selected Count
│  │  └── Confirm Button
│  └── Results Notification
└── Existing Assignments List (updated with status)
```

---

## Service Layer Design

### Existing Methods (M12)
```typescript
// Already implemented
assignVolunteer(activityId, { user_id, start_date?, notes?, hours_estimated? })
updateAssignment(activityId, assignmentId, { status?, hours_completed?, notes? })
getActivityAssignments(activityId) // Returns all assignments
```

### New Methods (M13)
```typescript
// Bulk assignment
assignMultipleVolunteers(activityId, userIds, { start_date?, notes?, hours_estimated? })

// Member operations
memberAcceptAssignment(assignmentId)
memberDeclineAssignment(assignmentId)

// Queries
getAssignmentConflicts(activityId, userId) // Check before assigning
getMemberAssignments(userId, filters) // Member's assignments
```

### API Endpoints

**Existing Endpoints** (from M12):
- `POST /activities/{id}/assignments` - Single assignment
- `GET /activities/{id}/assignments` - List all
- `PATCH /activities/{id}/assignments/{assignmentId}` - Update

**New Endpoints** (M13):
- `POST /activities/{id}/assignments/bulk` - Bulk assignment
- `POST /assignments/{id}/accept` - Member accept
- `POST /assignments/{id}/decline` - Member decline
- `GET /activities/{id}/check-conflicts?user_id=...` - Conflict check
- `GET /member/assignments?filters...` - Member's assignments
- `GET /assignments/{id}` - Single assignment detail
```

---

## React Query Strategy

### Query Keys

```typescript
// Activity queries (existing)
['activities', 'list', filters]
['activities', id]
['activities', id, 'assignments']

// Member queries (new)
['member', userId, 'assignments', filters]
['member', 'assignments', assignmentId]
['assignments', 'conflicts', activityId, userId]

// Admin queries (updated)
['activities', id, 'assignments'] // Add conflict info
```

### Cache Invalidation

**On Assignment Creation**:
- Invalidate: `['activities', activityId, 'assignments']`
- Invalidate: `['member', userId, 'assignments', ...]`
- Reason: Assignment list changed

**On Assignment Status Change** (Accept/Decline):
- Invalidate: `['member', userId, 'assignments', ...]`
- Invalidate: `['assignments', assignmentId]`
- Reason: Status changed

**On Bulk Assignment**:
- Invalidate: `['activities', activityId, 'assignments']`
- Invalidate: `['member', userId, 'assignments', ...]` for each member
- Reason: Multiple assignments created

---

## Permission Model

### Role-Based Access

```
Admin Can:
- Create assignments (POST /activities/{id}/assignments)
- Create bulk assignments (POST /activities/{id}/assignments/bulk)
- Update any assignment (PATCH /activities/{id}/assignments/{id})
- Delete assignments
- Mark assignments complete
- View all assignments (any member)
- Access admin detail page (AdminActivityDetailPage)
- Access member activities to verify (MemberActivityPage)

Member Can:
- Accept their own assignment (POST /assignments/{id}/accept)
- Decline their own assignment (POST /assignments/{id}/decline)
- View their own assignments
- Submit evidence for their assignments
- Access member detail page (MemberActivityDetailPage)
- Access member dashboard (MemberActivityDashboardPage)
- Access member activity list (MemberActivityPage)

Cannot:
- Create assignments for self
- Delete assignments
- Assign others
- See other members' assignments
- Modify others' assignments
- Delete own assignment (only decline)
```

### Route Protection

```typescript
// Public routes (none for activities in M13)

// Protected routes (auth required)
GET /member/activities - ProtectedRoute (all authenticated)
GET /member/activities/{id} - ProtectedRoute (all authenticated)
GET /member/dashboard - ProtectedRoute (all authenticated)
GET /member/assignments/{id} - ProtectedRoute (all authenticated)
POST /assignments/{id}/accept - ProtectedRoute + API auth
POST /assignments/{id}/decline - ProtectedRoute + API auth

// Admin routes (role required)
POST /activities/{id}/assignments/bulk - RoleRoute (admin only)
POST /activities/{id}/assignments - RoleRoute (admin only)
PATCH /activities/{id}/assignments/{id} - RoleRoute (admin only)
DELETE /activities/{id}/assignments/{id} - RoleRoute (admin only)
```

---

## Error Handling

### Conflict Detection Errors

```typescript
// Duplicate assignment
{
  code: 'ALREADY_ASSIGNED',
  message: 'Member already assigned to this activity',
  status: 409,
  details: {
    assignment_id: '...',
    existing_status: 'accepted'
  }
}

// Time conflict (if time-based)
{
  code: 'TIME_CONFLICT',
  message: 'Member has conflicting assignment during this period',
  status: 409,
  details: {
    conflicting_activity: 'Activity Y',
    conflicting_dates: ['2024-08-01', '2024-08-15']
  }
}

// Invalid activity status
{
  code: 'INVALID_ACTIVITY_STATUS',
  message: 'Cannot assign to cancelled or archived activity',
  status: 400,
  details: {
    current_status: 'cancelled'
  }
}
```

### Member Action Errors

```typescript
// Cannot accept (already accepted)
{
  code: 'INVALID_OPERATION',
  message: 'Assignment already accepted',
  status: 400,
  details: { current_status: 'accepted' }
}

// Cannot accept (not pending)
{
  code: 'INVALID_STATUS',
  message: 'Only pending assignments can be accepted',
  status: 400,
  details: { current_status: 'declined' }
}
```

---

## UI/UX Considerations

### Member Activity List
- Show only published activities
- Filter by category, priority, event
- Search by title/description
- Card layout with: title, category badge, priority badge, due date
- "View Details" CTA on each card

### Member Activity Detail
- Full activity information
- Prominent assignment status (if assigned)
- Quick action buttons (Accept/Decline)
- Evidence submission section (if assigned)
- Navigation back to list

### Member Dashboard
- Tabbed interface: All / Pending / Accepted / Completed
- Activity cards with status badge
- Progress bar for each
- Due date warnings (color-coded)
- Quick actions (Accept/Decline/View Details)

### Admin Bulk Assignment
- Modal interface for selection
- Multi-select list with search
- Show conflicts inline (red text, disabled state)
- Submit button only enabled if selections valid
- Success message after assignment
- List refreshes automatically

---

## Testing Strategy

### Unit Tests

**Service Methods**:
- `assignMultipleVolunteers()` creates multiple assignments
- `memberAcceptAssignment()` updates status correctly
- `getAssignmentConflicts()` detects duplicates
- Error handling for invalid inputs

**Hooks**:
- `useMemberAssignments()` queries correctly
- `useAcceptAssignment()` mutation works
- Conflict check hook displays warnings

**Utilities**:
- `canAcceptAssignment()` returns correct boolean
- `isAssignmentOverdue()` calculates correctly
- Status labels and colors apply correctly

### Integration Tests

**Assignment Workflow**:
- Create assignment → Member notified → Member accepts
- Create bulk → All members assigned → All notified
- Conflict detected → Admin prevented from assignment
- Late joining → Member joins in_progress activity

**Permissions**:
- Admin can assign, member cannot
- Member can accept/decline own assignment
- Member cannot see others' assignments
- Non-authenticated users blocked

### UI Tests

**Member Pages**:
- Activity list displays published only
- Filters work correctly
- Search functional
- Detail page shows correct activity
- Accept/Decline buttons work
- Dashboard shows all assignments

**Admin Enhancement**:
- Bulk form opens and closes
- Multi-select works
- Conflicts shown
- Submit creates assignments

---

## Performance Considerations

### Query Optimization
- Member assignment list paginated (10/page)
- Activity list paginated (10/page)
- Use query key filtering for efficient caching
- Lazy load evidence and reviews

### State Management
- Use local state for temporary UI state (search, filters)
- Use React Query for server state
- Avoid prop drilling with context if needed

### Bundle Impact
- New pages: ~15-20 KB
- New hooks: ~3-5 KB
- New utilities: ~2-3 KB
- Expected gzip increase: ~8-12 KB

---

## Deployment Checklist

- [ ] Build succeeds (0 errors)
- [ ] All tests pass (210+/210)
- [ ] Type checking passes
- [ ] ESLint passes
- [ ] All 15 tasks complete
- [ ] No regressions in M12 features
- [ ] Documentation updated
- [ ] Routes accessible
- [ ] Permissions enforced
- [ ] Performance acceptable
- [ ] Cross-browser tested
- [ ] Mobile responsive

---

## Success Metrics

✅ Members can browse activities  
✅ Admins can assign individually and in bulk  
✅ Conflicts detected and prevented  
✅ Members accept/decline assignments  
✅ Late-joining works  
✅ Notifications sent and navigable  
✅ Permissions enforced  
✅ Evidence submission works  
✅ Dashboard shows all assignments  
✅ Type-safe and well-tested  

