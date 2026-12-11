# Milestone 16 Specification — Submission, Review & Resubmission

**Version**: 1.0  
**Status**: Implementation Complete  
**Date**: August 2, 2026  

---

## Overview

Milestone 16 implements the complete submission and review workflow for member activity completions. Members can submit completed activities for administrator review, and administrators can review submissions, request changes, or approve completions. Members can resubmit if changes are required.

**Key Features:**
1. Submission preparation (summary display before submission)
2. Activity submission for review (completed status → submitted)
3. Read-only submitted state
4. Administrator review queue (pending submissions list)
5. Review details and evidence examination
6. Approval, rejection, or request for changes
7. Resubmission workflow with change history
8. Verified final state

---

## Requirements

### Requirement 1: Submission Preparation (Phase 1)
Display submission summary before member submits for review.

**Features:**
- Display submission summary with activity details
- Show progress summary (hours completed, etc.)
- Display evidence summary (uploaded files)
- Show required submission information
- Validate basic submission requirements
- Provide final submission confirmation

**Acceptance Criteria:**
- [ ] Submission summary displays correctly
- [ ] Progress history visible
- [ ] Evidence summary shows all files
- [ ] Required information clearly listed
- [ ] Validation prevents submission without evidence
- [ ] Confirmation dialog before submission

---

### Requirement 2: Activity Submission (Phase 2)
Enable members to submit completed activities for review.

**Features:**
- Member submits completed activity
- Display submission progress indicator
- Prevent duplicate submissions
- Wait for backend confirmation
- Display successful submission confirmation
- Handle backend validation errors

**Acceptance Criteria:**
- [ ] Submission endpoint called with correct payload
- [ ] Progress indicator displays during submission
- [ ] Duplicate submissions prevented
- [ ] Backend confirmation received and displayed
- [ ] Success message shown
- [ ] Validation errors handled gracefully

---

### Requirement 3: Submitted State (Phase 2)
Make submitted activities read-only.

**Features:**
- Make completed submission read-only
- Remove editing controls
- Remove evidence deletion controls
- Preserve evidence viewing
- Preserve progress viewing
- Display review status

**Acceptance Criteria:**
- [ ] Evidence cannot be deleted after submission
- [ ] Activity appears read-only in UI
- [ ] Evidence remains viewable
- [ ] Progress remains viewable
- [ ] Review status displays

---

### Requirement 4: Administrator Review Queue (Phase 3)
Create administrator review queue for submissions.

**Features:**
- Display all submissions awaiting review
- Show member information
- Show activity information
- Show submission timestamp
- Display review status
- Support documented filtering
- Support documented sorting
- Support pagination
- Display empty state when no reviews pending

**Acceptance Criteria:**
- [ ] All pending submissions displayed
- [ ] Filtering by status works
- [ ] Sorting by date works
- [ ] Pagination functional
- [ ] Empty state displays
- [ ] Member/activity info clear
- [ ] Timestamps accurate

---

### Requirement 5: Review Details (Phase 4-5)
Create Activity Review page for administrators.

**Features:**
- Display submitted progress
- Display submitted evidence
- Display previous review history
- Show member information
- Show activity information
- Display review controls

**Acceptance Criteria:**
- [ ] All submitted information visible
- [ ] Review controls accessible
- [ ] History displays chronologically
- [ ] Member/activity info accurate
- [ ] No sensitive data exposed

---

### Requirement 6: Needs Changes (Phase 5)
Implement NEEDS_CHANGES review action.

**Features:**
- Admin marks submission as needing changes
- Require administrator remarks
- Validate remarks before submission
- Display backend validation errors
- Refresh review state after success
- Display remarks prominently to member
- Allow member to continue activity
- Allow corrected resubmission

**Acceptance Criteria:**
- [ ] Admin can request changes with remarks
- [ ] Remarks required (cannot be empty)
- [ ] Member notified of required changes
- [ ] Member can resubmit
- [ ] Review status updates correctly

---

### Requirement 7: Resubmission (Phase 6)
Enable resubmission workflow for members.

**Features:**
- Display previous administrator remarks
- Preserve previous submission history
- Allow member to make required corrections
- Allow new progress where applicable
- Allow required evidence updates
- Submit corrected activity
- Preserve previous review history
- Refresh review state after resubmission

**Acceptance Criteria:**
- [ ] Admin remarks displayed to member
- [ ] Member can see previous submission
- [ ] Can add new evidence
- [ ] Can update hours/progress
- [ ] Resubmission updates assignment status
- [ ] Review history preserved

---

### Requirement 8: Verification (Phase 7)
Implement VERIFIED action for final approval.

**Features:**
- Implement VERIFIED review action
- Support administrator completion remark
- Display confirmation
- Prevent duplicate review actions
- Refresh review and assignment state after success
- Display Verified state to member

**Acceptance Criteria:**
- [ ] Admin can mark as verified
- [ ] Verification updates assignment status
- [ ] Member sees verified confirmation
- [ ] State persists correctly

---

### Requirement 9: Verified State (Phase 8)
Display final verified state to member.

**Features:**
- Display Verified status
- Display administrator remark where available
- Keep final submission read-only
- Keep submitted evidence viewable
- Keep review history viewable
- Remove further submission action

**Acceptance Criteria:**
- [ ] Verified status displays
- [ ] Evidence viewable
- [ ] History viewable
- [ ] No further actions possible
- [ ] Professional presentation

---

## API Contract

### New Endpoints (Milestone 16)

#### Member Submission

**POST /assignments/{id}/submit**
- Submit completed activity for review
- Member only
- Request: `{ notes?: string, hours_completed?: number }`
- Response: Updated Assignment with submission_date, review_status='pending'
- Error: 400 if missing evidence, 404 if not found

#### Admin Review Queue

**GET /admin/submissions**
- List all pending submissions for review
- Admin only
- Query: `skip, limit, status, sort_by, sort_order`
- Response: Paginated list of assignments with activity details
- Error: 401 if not admin

#### Admin Review Submission

**POST /assignments/{id}/review**
- Admin reviews submission and responds
- Admin only
- Request: `{ status: 'approved'|'needs_revision'|'rejected', remarks: string, revision_required_by?: string }`
- Response: Created Review record
- Error: 400 if remarks missing, 404 if not found

#### Get Assignment Reviews

**GET /assignments/{id}/reviews**
- Get full review history for assignment
- Response: Array of Review records in chronological order
- Error: 404 if not found

#### Verify Review

**POST /assignments/{id}/verify**
- Admin marks review as verified/complete
- Admin only
- Request: `{ remarks?: string }`
- Response: Updated Assignment with review_status='verified'
- Error: 404 if not found

---

## Type Changes

### Updated Types

**AssignmentStatus** — Added new statuses:
- `'submitted'` — Assignment submitted for review
- `'verified'` — Assignment verified and complete

**ReviewStatus** — Added 'verified' status:
- `'pending'` — Review awaiting admin action
- `'approved'` — Approved by admin (may not be final)
- `'rejected'` — Rejected by admin
- `'needs_revision'` — Member must make changes
- `'verified'` — Finalized and verified by admin

**Assignment** — Added submission/review fields:
```typescript
submission_date?: string         // ISO 8601
review_status?: ReviewStatus     // pending|approved|rejected|needs_revision|verified
admin_remarks?: string           // Admin feedback
revision_required_by?: string    // ISO 8601 deadline if needs_revision
verified_date?: string           // ISO 8601
verified_by_user_id?: string     // Admin who verified
verified_by_name?: string        // Admin name
```

**Review** — Updated structure:
```typescript
id: string
activity_id: string
assignment_id: string              // NEW — which member's submission
reviewed_by_user_id: string
reviewed_by_name: string
status: ReviewStatus
reviewed_date: string
remarks?: string                   // NEW — replaced 'comments'
evidence_ids?: string[]            // NEW
revision_required_by?: string
verified_date?: string
previous_reviews?: Review[]        // NEW — review history
```

---

## Routes

### New Routes

**Member Routes:**
- `GET /member/activities/:assignmentId/submit` — Submission preparation page
- `POST /member/activities/:assignmentId/submit` — Submit via form

**Admin Routes:**
- `GET /admin/review-queue` — List pending submissions
- `GET /admin/submissions/:assignmentId/review` — Review details page
- `POST /admin/submissions/:assignmentId/review` — Submit review

---

## Component Architecture

### Member Components

**SubmissionPreparation.tsx**
- Displays submission summary
- Activity details, progress, evidence
- Validation and confirmation
- Props: assignment, activity, evidence, isSubmitting, onSubmit, onCancel

**SubmissionProgress.tsx**
- Progress indicator during submission
- Shows: submitting, success, error states
- Auto-dismiss or manual dismiss
- Props: status, message, error, onDismiss

### Admin Components

**AdminReviewQueuePage.tsx**
- Lists all pending submissions
- Filtering by review status
- Sorting by date
- Pagination support
- Statistics cards

**AdminActivityReviewPage.tsx**
- Full review details
- Evidence gallery with fullscreen
- Review history timeline
- Review form with remarks
- Confirmation dialog

---

## Service Layer

### Activity Management Service Updates

```typescript
// Submit activity for review
async submitActivity(assignmentId: string, payload: {...}): Promise<Assignment>

// Get pending submissions
async getSubmissionsForReview(filters?: {...}): Promise<SubmissionsResponse>

// Submit review
async reviewSubmission(assignmentId: string, payload: {...}): Promise<Review>

// Get review history
async getAssignmentReviews(assignmentId: string): Promise<Review[]>

// Verify review
async verifyReview(assignmentId: string, payload: {...}): Promise<Assignment>
```

### React Query Hooks

```typescript
// Queries
useSubmissionsForReview(filters?, options?)
useAssignmentReviews(assignmentId?, options?)

// Mutations
useSubmitActivity()
useReviewSubmission()
useVerifyReview()
```

---

## UI/UX Patterns

### Submission Workflow (Member)

1. Member navigates to activity detail
2. If completed, sees "Submit for Review" button
3. Clicks button → SubmissionPreparation page
4. Reviews summary (activity, progress, evidence)
5. Confirms submission → SubmissionProgress (submitting)
6. Success → Redirected to activity detail
7. Activity now shows submission status

### Review Workflow (Admin)

1. Admin goes to Admin Review Queue
2. Sees list of pending submissions (sorted by date)
3. Can filter by status (pending, needs_revision, verified)
4. Clicks "View & Review" → AdminActivityReviewPage
5. Reviews evidence, history, member info
6. Selects action: Approve, Request Changes, or Reject
7. Enters remarks
8. If "Request Changes", sets deadline
9. Confirms → Review submitted
10. Returns to queue (updated)

### Resubmission Workflow (Member)

1. Member sees submission status with admin remarks
2. Status shows "Needs Changes"
3. Clicks "Resubmit with Changes"
4. Goes to SubmissionPreparation again
5. Can add/remove evidence
6. Can update hours if applicable
7. Sees previous remarks in the flow
8. Submits corrected version
9. Review history now shows both submissions

### Final State (Member)

1. After verification, member sees "✓ Verified"
2. Activity is completely read-only
3. Evidence remains viewable
4. History remains viewable
5. No further actions available
6. Assignment status is 'verified'

---

## Data Flow

```
Member completes activity
↓
Assignment.status = 'completed'
↓
Member clicks "Submit for Review"
↓
SubmissionPreparation page (review summary)
↓
Member confirms submission
↓
POST /assignments/{id}/submit
↓
Assignment.status = 'submitted'
Assignment.submission_date = now
Assignment.review_status = 'pending'
↓
Member sees submission status badge
↓
Admin goes to /admin/review-queue
↓
Sees pending submission in list
↓
Clicks "View & Review"
↓
AdminActivityReviewPage shows all details
↓
Admin reviews evidence & progress
↓
Admin chooses action:
  - "Approve" → review_status = 'approved' (pending verify)
  - "Needs Changes" → review_status = 'needs_revision' (deadline set)
  - "Reject" → review_status = 'rejected'
↓
If needs_revision:
  Member sees remarks & deadline
  ↓
  Member updates activity/evidence
  ↓
  Clicks "Resubmit with Changes"
  ↓
  Same flow, but review_history now includes previous review
  ↓
  Admin reviews again
  ↓
  Approves (or rejects/needs_revision again)
↓
If approved:
  Admin clicks "Mark as Verified"
  ↓
  POST /assignments/{id}/verify
  ↓
  Assignment.status = 'verified'
  Assignment.review_status = 'verified'
  Assignment.verified_date = now
  ↓
  Member sees final "✓ Verified" state
  ↓
  Everything read-only
  ↓
  Workflow complete
```

---

## Error Handling

### Validation Errors

- **No evidence**: Submission blocked with clear message
- **No hours completed**: Submission blocked
- **Empty remarks**: Review blocked
- **Missing deadline**: If needs_revision, deadline required

### Network Errors

- **Submission fails**: Show error, allow retry
- **Review fails**: Show error, allow retry
- **Timeout**: Show error with retry option

### Conflict Errors

- **Duplicate submission**: Prevent via UI (button disabled)
- **Concurrent review**: Lock, show "being reviewed" state
- **Status mismatch**: Show helpful error message

---

## Security Considerations

1. **Authorization**: Only admins can review, only member can submit their own
2. **Read-only enforcement**: Frontend UI enforces, backend validates
3. **Remarks visibility**: Only shown to assigned member
4. **Evidence access**: Only through proper endpoints
5. **No data leakage**: No other members' submissions visible

---

## Accessibility

- All status badges have text labels (not color-only)
- Review form has proper labels and ARIA attributes
- Timeline uses semantic HTML
- Evidence gallery keyboard navigable
- Error messages clear and accessible

---

## Testing

### Unit Tests
- Status checking functions
- Review status labels
- Formatting functions

### Integration Tests
- Submission flow end-to-end
- Review workflow
- Resubmission with history

### E2E Tests
- Member submits activity
- Admin reviews and approves
- Member sees verified state

---

## Deployment Notes

1. Ensure backend endpoints available before deploying
2. Backend must validate authorization (admin only)
3. Backend must prevent duplicate submissions
4. Review history must be preserved
5. Verified state must be immutable

---

## Future Enhancements

1. Bulk review actions (approve multiple at once)
2. Review templates for common remarks
3. Email notifications on submission/review
4. Auto-reject if past revision deadline
5. Review metrics/dashboard
6. Escalation workflow for disagreements

---

**Document Version**: 1.0  
**Status**: ✅ Complete  
**Last Updated**: August 2, 2026
