# Milestone 15 — Evidence & Offline Synchronization

**Status**: 🔧 Ready for Implementation  
**Phase**: Phase 5 (Member Experience Enhancement)  
**Version**: 1.0  
**Date**: August 2, 2026  

---

## Quick Start

This spec contains everything needed to implement Milestone 15. Start here:

1. **Read `requirements.md`** — Understand what needs to be built
2. **Read `design.md`** — Understand how to build it
3. **Review `tasks.md`** — Execute the implementation tasks in order
4. **Run tests after each task** — Verify no regressions
5. **Complete all tasks** — Full implementation
6. **Run final verification** — Confirm production readiness

---

## Overview

**Milestone 15** adds comprehensive evidence capture and offline synchronization features for members.

### What's Being Built

- ✅ Evidence capture interface (photos, videos)
- ✅ Evidence upload with progress tracking
- ✅ Reusable evidence gallery component
- ✅ Offline pending state management
- ✅ Automatic synchronization on reconnect
- ✅ Lost evidence detection and recovery
- ✅ Evidence limits and validation
- ✅ Responsive and accessible media controls

### Key Features

| Feature | Scope | Notes |
|---------|-------|-------|
| Evidence Capture | Photos & videos | Camera, gallery, file picker |
| Evidence Limits | 10 photos, 2 videos | Client-side + backend validation |
| Video Duration | Max 60 seconds | Frontend + backend enforcement |
| Upload Progress | Real-time tracking | Per-file + overall progress |
| Offline Support | Pending state | Local storage, automatic sync |
| Synchronization | Automatic | On reconnect, with retry |
| Lost Evidence | Detection | Inform member, no placeholders |
| Gallery | Reusable | Photos & videos, responsive |
| Accessibility | Full support | ARIA, keyboard, screen readers |

---

## Implementation Overview

### 7 Phases

**Phase 1: Evidence Capture Interface** (4 tasks)
- Evidence capture/upload interface
- Photo and video selection
- Evidence requirements display
- Selected evidence previews

**Phase 2: Evidence Limits & Validation** (3 tasks)
- Client-side photo limit (10)
- Client-side video limit (2)
- Video duration validation (60s)
- Display current counts and errors

**Phase 3: Evidence Upload** (4 tasks)
- Upload progress display
- Individual file states
- Distinguish pending vs synchronized
- Retry on failure

**Phase 4: Evidence Gallery Component** (3 tasks)
- Reusable gallery component
- Photo previews
- Video previews
- Media type indicators

**Phase 5: Offline Support** (4 tasks)
- Detect connectivity loss
- Preserve pending updates locally
- Preserve pending evidence locally
- Display pending state clearly

**Phase 6: Synchronization** (4 tasks)
- Detect restored connectivity
- Automatic synchronization attempt
- Display sync progress
- Handle sync failures

**Phase 7: Lost Evidence Handling** (2 tasks)
- Detect unavailable evidence
- Inform member of loss
- Prevent placeholders
- Do not mark as submitted

**Phase 8: Routing & Verification** (4 tasks)
- Integration into existing pages
- Routing updates
- Final verification
- Production readiness

---

## Architecture

### New Components

```typescript
EvidenceCapture           // Capture interface
EvidencePreviews          // Selected items display
EvidenceUpload            // Upload with progress
EvidenceGallery           // Reusable gallery
OfflinePendingIndicator   // Offline state
SynchronizationStatus     // Sync progress
```

### New Hooks

```typescript
useEvidenceCapture()      // File capture management
useEvidenceUpload()       // Upload with progress
useEvidenceGallery()      // Gallery data
useOfflineState()         // Connectivity detection
usePendingEvidence()      // Local pending storage
useSynchronization()      // Sync orchestration
```

### New Service Methods

```typescript
uploadEvidence()          // Upload files
getEvidenceProgress()     // Upload tracking
getPendingEvidence()      // Local storage retrieval
synchronizePending()      // Sync orchestration
```

### New Routes

```typescript
/member/activities/:id/evidence   // Evidence capture
```

---

## Key Features

### 1. Evidence Capture
- Photo capture from camera or gallery
- Video capture from camera or gallery
- Evidence requirements display
- Selected items preview
- Remove before submit

### 2. Evidence Limits
- Max 10 photos (client-side + server)
- Max 2 videos (client-side + server)
- Max 60 seconds per video
- Display current count
- Display validation errors
- Backend authoritative

### 3. Evidence Upload
- Real-time progress (per file)
- Overall progress display
- Distinguish pending from synced
- Handle failures
- Retry mechanism
- Never show failed as synced

### 4. Evidence Gallery
- Reusable component
- Photo previews with thumbnails
- Video previews with duration
- Media type indicators
- Synchronization state
- Responsive layout
- Accessible controls

### 5. Offline Support
- Detect connectivity loss
- Preserve pending progress updates
- Preserve pending evidence locally
- Clear pending state indicator
- Avoid representing local as server data

### 6. Synchronization
- Detect connectivity restored
- Automatic sync attempt
- Display progress
- Handle failures
- Retry mechanism
- Prevent duplicates

### 7. Lost Evidence
- Detect unavailable evidence
- Inform member
- Require recapture
- No placeholders
- No false submission

---

## Data Model

```typescript
// Evidence file
interface Evidence {
  id?: string              // Server ID (absent if pending)
  local_id: string         // Client-side ID
  activity_id: string
  file_type: 'photo' | 'video'
  file_name: string
  file_size: number
  mime_type: string
  duration?: number        // Video only
  upload_status: 'pending' | 'uploading' | 'succeeded' | 'failed'
  progress?: number        // 0-100
  error?: string
  created_at: string
  synchronized_at?: string
}

// Evidence validation limits
interface EvidenceLimits {
  max_photos: 10
  max_videos: 2
  max_video_duration: 60   // seconds
}

// Offline pending state
interface PendingState {
  pending_updates: ProgressUpdate[]
  pending_evidence: Evidence[]
  synchronized_at: string
  is_synced: boolean
}
```

---

## Verification Requirements

### Test Scenarios

1. **Evidence Capture**
   - Member captures photo
   - Member captures video
   - Requirements display
   - Previews show
   - Removal works

2. **Evidence Limits**
   - 10 photo limit enforced
   - 2 video limit enforced
   - 60-second video limit enforced
   - Counters display
   - Errors display

3. **Evidence Upload**
   - Upload progress shows
   - Per-file state displays
   - Failed ≠ succeeded
   - Retry works
   - Backend state refreshes

4. **Evidence Gallery**
   - Photos display with previews
   - Videos display with previews
   - Type indicators present
   - Sync state shows
   - Responsive on all sizes

5. **Offline Support**
   - Connectivity loss detected
   - Pending state preserved
   - Pending state displayed
   - Local ≠ server data

6. **Synchronization**
   - Connectivity restored detected
   - Auto sync attempted
   - Progress displayed
   - Failures handled
   - Duplicates prevented

7. **Lost Evidence**
   - Missing evidence detected
   - Member informed
   - Recapture required
   - No placeholders
   - Not marked submitted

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
- ✅ Offline capable
- ✅ Synchronization robust

---

## Files to Read

**Understanding Requirements**:
- `requirements.md` - 7 detailed requirements with criteria

**Understanding Design**:
- `design.md` - Architecture, data flows, component structure

**Implementation Tasks**:
- `tasks.md` - Implementation tasks in order of dependency

---

## Key Decisions

### Architecture

1. **Local Storage for Offline** — IndexedDB for pending data
2. **Automatic Synchronization** — No manual retry from user
3. **Evidence Immutability** — Once uploaded, not editable
4. **Backend Authoritative** — Server-side validation final
5. **Lost Evidence Handling** — Inform & require recapture

### Data Model

- Evidence with local and server IDs
- Upload status tracking (pending → uploading → succeeded/failed)
- Synchronization timestamp
- Error messages for user feedback
- Progress tracking per file

### UI/UX

- Simple capture interface
- Clear evidence requirements
- Real-time upload progress
- Offline state indicators
- Accessible media controls
- Responsive layout

---

## Deployment

### Prerequisites
- ✅ Milestone 14 complete and deployed
- ✅ Backend evidence endpoints available
- ✅ Offline storage capability (IndexedDB)
- ✅ Connectivity detection available
- ✅ Database supports evidence tracking

### Steps
1. Complete all tasks
2. Run full test suite
3. Verify no regressions from M14
4. Deploy to production
5. Verify offline functionality
6. Monitor sync processes

### Rollback
- Revert to Milestone 14
- Clear offline storage
- No data migration needed
- Member pages still work

---

## Success Criteria

- ✅ All 7 requirements implemented
- ✅ All tasks completed
- ✅ All verification scenarios pass
- ✅ All quality checks pass
- ✅ Type-safe implementation
- ✅ Production-ready code
- ✅ Comprehensive documentation
- ✅ Zero breaking changes

---

## Timeline Estimate

- Phase 1 (Capture): 2-3 hours
- Phase 2 (Limits): 1-2 hours
- Phase 3 (Upload): 2-3 hours
- Phase 4 (Gallery): 2-3 hours
- Phase 5 (Offline): 2-3 hours
- Phase 6 (Sync): 2-3 hours
- Phase 7 (Lost): 1-2 hours
- Phase 8 (Routing & Verification): 2-3 hours
- **Total**: 3-4 days of development

---

## What's NOT in This Milestone

- Advanced image editing
- Bulk evidence operations
- Evidence analytics
- Evidence sharing between members
- Automated evidence generation
- AI-based evidence validation
- Evidence expiration policies

These are future enhancements.

---

## Next After This

**Milestone 16** will likely cover:
- Advanced Activity Workflows
- Member Notifications
- Admin Reporting & Analytics
- System Optimization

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
milestone-15-evidence-offline/
├── SPEC.md                 ← You are here
├── requirements.md         ← 7 requirements with criteria
├── design.md              ← Architecture & design decisions
└── tasks.md               ← Implementation tasks
```

---

**Prepared By**: Kiro AI Agent  
**Status**: ✅ Ready for Implementation  
**Confidence**: High (builds on proven M14 patterns)  

Begin with Task 1 in `tasks.md` →
