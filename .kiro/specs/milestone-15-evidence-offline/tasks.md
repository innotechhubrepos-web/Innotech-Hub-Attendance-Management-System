# Implementation Tasks — Milestone 15: Evidence & Offline Synchronization

**Version**: 1.0  
**Status**: Ready  
**Date**: August 2, 2026  
**Total Tasks**: 28  

---

## Overview

This task list provides 28 actionable implementation tasks organized in 8 phases. Each task includes:
- Clear objective and success criteria
- Dependencies on previous tasks
- References to requirements and design sections
- Verification steps

**Estimated Timeline**: 3-4 days of development

---

## Phase 1: Evidence Capture Interface (4 tasks)

### Task 1.1: Create Evidence Capture Component

**Objective**: Implement EvidenceCapture component for photos and videos

**What to Implement**:
- Create `src/pages/member/evidence/EvidenceCapture.tsx`
- Camera capture mode (photo)
- Camera capture mode (video)
- Gallery selection mode
- File picker mode
- Display evidence requirements
- Show captured/selected items

**Requirements**: 1  
**Design Section**: 2 (Component Architecture)

**Success Criteria**:
- Component renders without errors
- All capture modes functional
- Requirements display clearly
- Captured/selected items show
- Loading state during capture
- Error handling for permissions
- Responsive layout

**Verification**: Run `npm run type-check` (0 TS errors), Visual check

---

### Task 1.2: Implement Evidence Preview Display

**Objective**: Show selected evidence with preview capability

**What to Implement**:
- Create `src/components/evidence/EvidencePreview.tsx`
- Display photo thumbnail
- Display video thumbnail with duration
- Show file information (name, size)
- Remove button (before submit)
- Loading state during preview
- Error handling

**Requirements**: 1  
**Design Section**: 2 (Component Architecture)

**Success Criteria**:
- Previews display correctly
- Photos show thumbnails
- Videos show duration overlay
- File info displays
- Remove button works
- No errors on invalid files
- Responsive sizing

**Verification**: Run `npm run type-check` (0 TS errors), Visual check

---

### Task 1.3: Add Requirements Display

**Objective**: Display evidence requirements before capture

**What to Implement**:
- Requirements section in EvidenceCapture
- Show what constitutes valid evidence
- Display accepted file types
- Show size limits
- Display quality requirements
- Make dismissible

**Requirements**: 1  
**Design Section**: 2 (Component Architecture)

**Success Criteria**:
- Requirements display clearly
- All requirements visible
- Can be dismissed
- Format professional
- Information accurate

**Verification**: Manual testing, visual check

---

### Task 1.4: Phase 1 Checkpoint - Capture Works

**Objective**: Verify capture interface functional

**What to Verify**:
- [ ] Run `npm run type-check` (0 TS errors)
- [ ] Run `npm run lint` (0 ESLint errors)
- [ ] Component loads
- [ ] All capture modes work
- [ ] Requirements display
- [ ] Previews show
- [ ] Remove works
- [ ] Responsive

**Requirements**: 1  
**Design Section**: 2

**Success Criteria**:
- No errors
- All features work
- Responsive
- Professional appearance

**Verification**: Manual testing, linting

---

## Phase 2: Evidence Limits & Validation (3 tasks)

### Task 2.1: Implement Photo Limit (10 max)

**Objective**: Enforce maximum of 10 photographs

**What to Implement**:
- Add validation logic to EvidenceCapture
- Disable photo capture when limit reached
- Show "10 of 10" counter
- Display message when limit reached
- Block submission if exceeded

**Requirements**: 2  
**Design Section**: 3 (Validation Strategy)

**Success Criteria**:
- 10 photo limit enforced
- Counter displays
- Message shows when full
- Cannot select 11th photo
- UX clear and helpful

**Verification**: Manual testing

---

### Task 2.2: Implement Video Limit (2 max) & Duration (60s)

**Objective**: Enforce maximum of 2 videos and 60-second duration

**What to Implement**:
- Add video count validation
- Add video duration validation
- Show "1 of 2" counter for videos
- Display duration overlay on previews
- Show error if > 60 seconds
- Block selection if limits exceeded

**Requirements**: 2  
**Design Section**: 3 (Validation Strategy)

**Success Criteria**:
- 2 video limit enforced
- 60-second duration validated
- Counters display correctly
- Messages show violations
- Cannot select 3rd video
- Cannot select video > 60s
- Error messages clear

**Verification**: Manual testing

---

### Task 2.3: Display Backend Validation Errors

**Objective**: Show backend validation failures to member

**What to Implement**:
- Capture backend validation errors
- Display user-friendly messages
- Show which files failed validation
- Provide retry option
- Do not proceed if validation fails

**Requirements**: 2  
**Design Section**: 5 (Error Handling)

**Success Criteria**:
- Backend errors displayed
- Messages user-friendly
- File details shown
- Retry available
- Upload prevented

**Verification**: Manual testing

---

## Phase 3: Evidence Upload (4 tasks)

### Task 3.1: Create Upload Service & Hooks

**Objective**: Implement evidence upload with progress tracking

**What to Implement**:
- Create `src/services/evidence-service.ts`
- Implement `uploadEvidence()` method
- Implement `getEvidenceProgress()` method
- Create `src/hooks/use-evidence-upload.ts`
- Create upload progress tracking

**Requirements**: 3  
**Design Section**: 4 (Service Layer)

**Success Criteria**:
- Service methods work
- Hooks properly typed
- Progress tracking accurate
- Error handling included
- No TypeScript errors

**Verification**: Run `npm run type-check` (0 TS errors)

---

### Task 3.2: Create Upload Progress Display

**Objective**: Display upload progress to member

**What to Implement**:
- Create `src/pages/member/evidence/UploadProgress.tsx`
- Overall progress bar (0-100%)
- Per-file progress display
- Per-file status indicators
- Cancel / Retry buttons
- Animation during upload

**Requirements**: 3  
**Design Section**: 2 (Component Architecture)

**Success Criteria**:
- Progress displays accurately
- Per-file status shows
- Indicators update smoothly
- Buttons functional
- Responsive layout

**Verification**: Manual testing, visual check

---

### Task 3.3: Distinguish Pending vs Synchronized Evidence

**Objective**: Show upload status clearly

**What to Implement**:
- Add upload status tracking
- Show "pending" state during upload
- Show "synchronized" state after success
- Show "failed" state on failure
- Display appropriate icons/badges
- Color coding or visual distinction

**Requirements**: 3  
**Design Section**: 2 (Component Architecture)

**Success Criteria**:
- States distinguish clearly
- Badges/icons display
- Styling professional
- No confusion possible
- Accessible (not color-only)

**Verification**: Visual check, accessibility review

---

### Task 3.4: Implement Failure Handling & Retry

**Objective**: Handle upload failures gracefully

**What to Implement**:
- Catch upload errors
- Display error messages
- Provide retry button
- Preserve failed evidence
- Never mark failed as succeeded
- Clear error handling

**Requirements**: 3  
**Design Section**: 7 (Error Handling)

**Success Criteria**:
- Errors handled gracefully
- Messages user-friendly
- Retry functional
- Failed never shown as succeeded
- UX remains usable

**Verification**: Manual testing

---

## Phase 4: Evidence Gallery Component (3 tasks)

### Task 4.1: Create Evidence Gallery Component

**Objective**: Implement reusable gallery for viewing evidence

**What to Implement**:
- Create `src/components/evidence/EvidenceGallery.tsx`
- Display all evidence items
- Show photo thumbnails
- Show video thumbnails with duration
- Responsive grid layout
- Loading and error states

**Requirements**: 4  
**Design Section**: 2 (Component Architecture)

**Success Criteria**:
- Gallery renders
- All items display
- Responsive grid works
- Loading/error states display
- No TypeScript errors

**Verification**: Run `npm run type-check` (0 TS errors), Visual check

---

### Task 4.2: Add Media Previews & Playback

**Objective**: Implement photo viewing and video playback

**What to Implement**:
- Fullscreen photo viewing
- Click to expand feature
- Video player with controls
- Seek bar, play/pause, volume
- Mobile-friendly playback
- Accessible controls (keyboard)

**Requirements**: 4  
**Design Section**: 2 (Component Architecture)

**Success Criteria**:
- Photos view fullscreen
- Videos play with controls
- Controls work properly
- Keyboard navigation works
- Mobile responsive
- ARIA labels present

**Verification**: Manual testing on mobile/desktop

---

### Task 4.3: Add Synchronization State Indicators

**Objective**: Show upload/sync status in gallery

**What to Implement**:
- Display checkmark for synchronized
- Display "pending" badge for pending
- Display "failed" badge for failed
- Show retry button for failed
- Clear visual distinction
- Non-color indicators (WCAG)

**Requirements**: 4  
**Design Section**: 2 (Component Architecture)

**Success Criteria**:
- States clearly visible
- Icons/badges display
- Retry available for failed
- Accessible (not color-only)
- Professional appearance

**Verification**: Visual check, accessibility review

---

## Phase 5: Offline Support (4 tasks)

### Task 5.1: Implement Connectivity Detection

**Objective**: Detect online/offline state

**What to Implement**:
- Create `src/lib/connectivity.ts`
- Monitor `navigator.onLine`
- Listen to online/offline events
- Provide `useOfflineState()` hook
- Periodic connectivity check
- Reliable detection

**Requirements**: 5  
**Design Section**: 6 (Offline Strategy)

**Success Criteria**:
- Detection accurate
- Events fire correctly
- Hook provides state
- No false positives
- Reliable detection

**Verification**: Manual testing (toggle offline)

---

### Task 5.2: Create Local Storage for Pending Data

**Objective**: Store pending evidence and updates locally

**What to Implement**:
- Create `src/lib/db/offline-db.ts`
- Setup IndexedDB schema
- Store pending evidence files
- Store pending progress updates
- Preserve metadata
- Handle quota exceeded
- Expose storage interface

**Requirements**: 5  
**Design Section**: 6 (Offline Strategy)

**Success Criteria**:
- IndexedDB works
- Data persists
- Large files supported
- Quota handling works
- No data corruption
- Interface clear

**Verification**: Browser DevTools inspection

---

### Task 5.3: Preserve Pending Evidence Offline

**Objective**: Save captured evidence when offline

**What to Implement**:
- When offline and uploading
- Store files to IndexedDB
- Store metadata locally
- Mark as "pending"
- Show pending indicator
- Allow viewing pending items

**Requirements**: 5  
**Design Section**: 6 (Offline Strategy)

**Success Criteria**:
- Evidence stored locally
- Files retrievable
- Metadata complete
- Indicators show
- Can view pending
- No data loss

**Verification**: Manual testing offline

---

### Task 5.4: Display Clear Pending Synchronization State

**Objective**: Clearly indicate pending/offline status to member

**What to Implement**:
- Create `src/components/evidence/OfflinePendingIndicator.tsx`
- Show offline badge
- Show pending count
- Show sync in progress
- Clear messaging
- Never confuse local with server data

**Requirements**: 5  
**Design Section**: 8 (UI/UX Considerations)

**Success Criteria**:
- Indicator clear
- Count accurate
- Messaging clear
- No confusion possible
- Accessible
- Professional appearance

**Verification**: Visual check, accessibility review

---

## Phase 6: Synchronization (4 tasks)

### Task 6.1: Detect Connectivity Restoration

**Objective**: Detect when network becomes available

**What to Implement**:
- Listen to online event
- Detect network restoration
- Trigger sync process
- Show sync starting
- Reliable detection

**Requirements**: 6  
**Design Section**: 6 (Offline Strategy)

**Success Criteria**:
- Detection works reliably
- Sync triggers
- User informed
- No delays
- Reliable

**Verification**: Manual testing (toggle offline/online)

---

### Task 6.2: Implement Automatic Synchronization

**Objective**: Automatically sync pending data on reconnect

**What to Implement**:
- Create sync orchestration logic
- Retrieve pending from IndexedDB
- Upload evidence files
- Submit progress updates
- Handle partial failures
- Prevent duplicates
- Clear synced data

**Requirements**: 6  
**Design Section**: 6 (Sync Orchestration)

**Success Criteria**:
- Sync happens automatically
- All pending synced
- No duplicates
- Failures handled
- Partial success ok
- Synced data cleared

**Verification**: Manual testing offline → online

---

### Task 6.3: Display Synchronization Progress

**Objective**: Show sync progress to member

**What to Implement**:
- Show sync starting
- Display file count
- Show progress per file
- Display overall progress
- Show completion
- Display errors

**Requirements**: 6  
**Design Section**: 8 (UI/UX Considerations)

**Success Criteria**:
- Progress displays
- Updates smoothly
- Completion shown
- Errors displayed
- UX clear
- Responsive

**Verification**: Manual testing, visual check

---

### Task 6.4: Handle Sync Failures & Retry

**Objective**: Handle sync failures gracefully

**What to Implement**:
- Catch sync errors
- Preserve pending data
- Display error message
- Provide retry option
- Exponential backoff
- Clear error context

**Requirements**: 6  
**Design Section**: 7 (Error Handling)

**Success Criteria**:
- Errors handled gracefully
- Data preserved
- Messages user-friendly
- Retry available
- Backoff works
- No data loss

**Verification**: Manual testing, simulate errors

---

## Phase 7: Lost Evidence Handling (2 tasks)

### Task 7.1: Detect Lost Evidence

**Objective**: Detect when evidence files are no longer available

**What to Implement**:
- Before sync, check file availability
- Detect missing local files
- Identify which evidence lost
- Mark as "lost"
- Block sync of affected update

**Requirements**: 7  
**Design Section**: 6 (Error Handling)

**Success Criteria**:
- Detection works
- Lost items identified
- Sync blocked appropriately
- Clear identification
- No false positives

**Verification**: Manual testing (delete local files)

---

### Task 7.2: Inform Member & Require Recapture

**Objective**: Tell member about lost evidence and recovery

**What to Implement**:
- Show lost evidence notification
- Explain what happened
- Offer recapture option
- Block sync with missing evidence
- Allow recapture and retry
- Clear messaging

**Requirements**: 7  
**Design Section**: 7 (Error Handling)

**Success Criteria**:
- Message clear
- Cause explained
- Recovery possible
- Recapture works
- UX helpful
- No placeholders created

**Verification**: Manual testing

---

## Phase 8: Routing & Verification (4 tasks)

### Task 8.1: Add Evidence Routes & Navigation

**Objective**: Add routes for evidence feature

**What to Implement**:
- Add route: `/member/activities/:id/evidence` → EvidenceCapture
- Update navigation to show evidence button
- Add breadcrumbs
- Update member menu
- Test navigation

**Requirements**: All  
**Design Section**: 2 (Component Architecture)

**Success Criteria**:
- Routes work
- Navigation links visible
- Breadcrumbs correct
- No broken links
- Routing protected

**Verification**: Manual navigation testing

---

### Task 8.2: Integrate Evidence into Activity Detail

**Objective**: Add evidence gallery and capture to activity detail

**What to Implement**:
- Add EvidenceGallery to detail page
- Add "Add Evidence" button
- Show pending state indicator
- Show sync status
- Integrate offline indicator
- Test integration

**Requirements**: All  
**Design Section**: 2 (Component Architecture)

**Success Criteria**:
- Gallery displays
- Button works
- Indicators show
- No layout issues
- Responsive
- No TypeScript errors

**Verification**: Run `npm run type-check` (0 TS errors), Visual check

---

### Task 8.3: Final Build & Type Check

**Objective**: Ensure entire project builds and passes checks

**What to Run**:
- [ ] `npm run type-check` (0 TS errors)
- [ ] `npm run lint` (0 ESLint errors)
- [ ] `npm run build` (succeeds)
- [ ] Check for warnings

**Requirements**: All  
**Design Section**: 9 (Implementation Notes)

**Success Criteria**:
- Build succeeds
- No TypeScript errors
- No ESLint errors
- No warnings
- Production ready

**Verification**: Terminal output clean

---

### Task 8.4: Final Checkpoint - Verification Complete

**Objective**: Verify all requirements met and ready for production

**What to Verify**:
- [ ] All 7 requirements implemented
- [ ] All 28 tasks completed
- [ ] No TypeScript errors
- [ ] No ESLint errors
- [ ] Build succeeds
- [ ] All tests pass
- [ ] Offline functionality works
- [ ] Sync functionality works
- [ ] No regressions from M14
- [ ] Type-safe (no `any` types)
- [ ] Error handling complete
- [ ] All states display correctly

**Requirements**: All  
**Design Section**: All

**Success Criteria**:
- All requirements verified
- No issues found
- Ready for production
- Confidence high

**Verification**: Manual end-to-end testing

---

## Summary

**Total Tasks**: 28  
**Phases**: 8  
**Estimated Time**: 3-4 days

### Task Breakdown by Type

**Capture Interface**: 4 tasks (Phase 1)  
**Limits & Validation**: 3 tasks (Phase 2)  
**Upload**: 4 tasks (Phase 3)  
**Gallery**: 3 tasks (Phase 4)  
**Offline**: 4 tasks (Phase 5)  
**Synchronization**: 4 tasks (Phase 6)  
**Lost Evidence**: 2 tasks (Phase 7)  
**Routing & Verification**: 4 tasks (Phase 8)  

### Dependencies

- Phase 1 must complete before Phase 2
- Phase 2 must complete before Phase 3
- Phase 3 must complete before Phase 4
- Phase 4 must complete before Phase 5
- Phase 5 must complete before Phase 6
- Phase 6 must complete before Phase 7
- Phase 7 must complete before Phase 8
- Each checkpoint must pass before proceeding

### Quality Gates

After each checkpoint task:
- Run `npm run type-check` (must pass)
- Run `npm run lint` (must pass)
- Visual inspection (no obvious issues)
- Manual testing (core features work)

---

**Document Version**: 1.0  
**Status**: ✅ Ready for Implementation  
**Last Updated**: August 2, 2026
