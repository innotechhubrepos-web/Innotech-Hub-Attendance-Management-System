# Requirements — Milestone 15: Evidence & Offline Synchronization

**Version**: 1.0  
**Status**: Approved  
**Date**: August 2, 2026  

---

## Introduction

Milestone 15 adds comprehensive evidence capture and offline synchronization capabilities to the member experience. Members can now capture photos and videos as evidence of completed work, upload them with progress tracking, and continue working offline with automatic synchronization when connectivity is restored.

This builds on Milestone 14 (Member Activities & Progress Tracking) and Milestone 13 (Member Activity Features).

---

## Glossary

- **Evidence**: Photos or videos submitted as proof of work completion
- **Capture**: Taking a photo or recording a video using device camera or file picker
- **Upload**: Transmitting evidence files to backend storage
- **Gallery**: Browsing and viewing uploaded or pending evidence
- **Offline**: No network connectivity; local-only operations
- **Pending**: Locally created but not yet synchronized with server
- **Synchronized**: Confirmed as received and stored on backend
- **Lost Evidence**: Locally referenced evidence that is no longer accessible
- **Connectivity**: Network availability status

---

## Requirements

### Requirement 1: Evidence Capture Interface

**User Story**: As a member, I want to capture photos and videos as evidence of completed work, so that I can submit proof of my progress.

**Success Criteria**:

1. WHEN a member clicks "Add Evidence" THEN the system SHALL display an evidence capture interface
2. WHEN the capture interface displays THEN the system SHALL show evidence requirements for the activity
3. WHEN the member taps the camera icon THEN the system SHALL allow capturing a photo using the device camera
4. WHEN the member taps the gallery icon THEN the system SHALL allow selecting photos/videos from device gallery
5. WHEN the member taps the file picker THEN the system SHALL allow selecting any supported evidence file
6. WHEN evidence is selected THEN the system SHALL display a preview of the selected item
7. WHEN multiple items are selected THEN the system SHALL display all selected items with previews
8. WHEN the member removes a selected item THEN the system SHALL remove it from the list (before upload)
9. WHEN the member clicks submit THEN the system SHALL upload all selected evidence
10. WHEN the upload completes THEN the system SHALL close the capture interface

**Details**:
- Supported formats: JPEG, PNG for photos; MP4, MOV for videos
- Capture modes: Camera (photo/video), gallery selection, file picker
- Preview: Thumbnail for photos, duration + thumbnail for videos
- Remove: Available only before successful submission
- Submit: Only enabled after evidence selected and requirements shown
- Responsive: Works on all screen sizes

**References**: Design Section 2 (Component Architecture), Section 4 (Evidence Capture Flow)

---

### Requirement 2: Evidence Limits & Validation

**User Story**: As a system, I want to enforce limits on evidence uploads, so that storage remains manageable and user experience stays responsive.

**Success Criteria**:

1. WHEN evidence is being captured THEN the system SHALL enforce a client-side maximum of 10 photographs
2. WHEN evidence is being captured THEN the system SHALL enforce a client-side maximum of 2 videos
3. WHEN a video is selected THEN the system SHALL validate maximum duration of 60 seconds
4. WHEN the limit is reached THEN the system SHALL disable further selection and show message
5. WHEN the system displays the interface THEN the system SHALL show current photo count (e.g., "2 of 10")
6. WHEN the system displays the interface THEN the system SHALL show current video count (e.g., "1 of 2")
7. WHEN backend validation fails THEN the system SHALL display backend error message to member
8. WHEN a violation occurs THEN the system SHALL prevent upload and display reason

**Details**:
- Photo limit: 10 per progress update (client-side constraint)
- Video limit: 2 per progress update (client-side constraint)
- Video duration: 60 seconds maximum (enforced client-side during capture)
- Counters: Display current vs. maximum
- Backend: Server-side validation is authoritative
- Errors: User-friendly messages explain violations
- Prevention: Cannot exceed limits at upload time

**References**: Design Section 3 (Validation Strategy), Section 5 (Evidence Limits)

---

### Requirement 3: Evidence Upload

**User Story**: As a member, I want to see upload progress and know when evidence is successfully uploaded, so that I understand the status of my evidence submission.

**Success Criteria**:

1. WHEN evidence is being uploaded THEN the system SHALL display overall upload progress (0-100%)
2. WHEN multiple files are uploading THEN the system SHALL display individual file status
3. WHEN a file is queued THEN the system SHALL show it as "pending"
4. WHEN a file is being uploaded THEN the system SHALL show it as "uploading" with progress
5. WHEN a file uploads successfully THEN the system SHALL show it as "synchronized"
6. WHEN a file fails to upload THEN the system SHALL show it as "failed"
7. WHEN a file upload fails THEN the system SHALL never display it as synchronized
8. WHEN all files upload successfully THEN the system SHALL refresh backend evidence state

**Details**:
- Overall progress: Aggregate of all files
- Per-file progress: Individual file percentage
- States: pending → uploading → succeeded/failed
- Visualization: Progress bar per file, overall bar
- Retry: Failed uploads can be retried
- Synchronization: Once succeeded, file marked as server-confirmed
- State accuracy: Failed never shown as succeeded

**References**: Design Section 3 (Upload Orchestration), Section 6 (Progress Tracking)

---

### Requirement 4: Evidence Gallery Component

**User Story**: As a member, I want to view photos and videos I've submitted as evidence, so that I can review what I've uploaded.

**Success Criteria**:

1. WHEN an activity has evidence THEN the system SHALL display all evidence items
2. WHEN displaying evidence THEN the system SHALL show photo thumbnails with preview capability
3. WHEN displaying evidence THEN the system SHALL show video thumbnails with duration overlay
4. WHEN a member taps a photo THEN the system SHALL display it in fullscreen or lightbox
5. WHEN a member taps a video THEN the system SHALL allow playback with controls
6. WHEN evidence is synchronized THEN the system SHALL indicate it with a checkmark or label
7. WHEN evidence is pending THEN the system SHALL indicate it with a "pending" badge
8. WHEN evidence failed to upload THEN the system SHALL indicate it with a "failed" badge
9. WHEN viewing on mobile THEN the system SHALL display responsive grid layout
10. WHEN viewing on desktop THEN the system SHALL display multi-column responsive grid

**Details**:
- Component: Reusable gallery component
- Thumbnails: Photos and videos with proper aspect ratios
- Playback: Native video player with controls
- State indicators: Checkmark (synced), badge (pending), badge (failed)
- Accessibility: Keyboard navigation, ARIA labels, screen reader support
- Responsive: 1-column (mobile), 2-column (tablet), 3+ columns (desktop)

**References**: Design Section 2 (Gallery Component), Section 7 (Responsive Design)

---

### Requirement 5: Offline Pending State

**User Story**: As a member, I want to continue working offline and have my progress and evidence preserved, so that I can complete work without constant internet connectivity.

**Success Criteria**:

1. WHEN network connectivity is lost THEN the system SHALL detect the loss
2. WHEN the member submits progress offline THEN the system SHALL preserve the update locally
3. WHEN the member captures evidence offline THEN the system SHALL preserve the evidence files locally
4. WHEN data is stored locally THEN the system SHALL display a "pending synchronization" indicator
5. WHEN displaying pending data THEN the system SHALL never represent it as server-confirmed
6. WHEN the member views pending data THEN the system SHALL clearly indicate it is not yet synchronized
7. WHEN local storage is available THEN the system SHALL use IndexedDB for persistence
8. WHEN the app is closed offline THEN the system SHALL preserve pending data for later sync

**Details**:
- Detection: Monitor navigator.onLine or connectivity service
- Storage: IndexedDB for large evidence files, localStorage for metadata
- Indicators: "Pending" badge, different styling, "Syncing" spinner
- Preservation: Both progress updates and evidence files stored
- Clarity: Never confuse local with server data
- Persistence: Survive app closure and page refresh
- Capacity: IndexedDB typically 50MB+, sufficient for evidence

**References**: Design Section 4 (Offline Strategy), Section 8 (Local Storage)

---

### Requirement 6: Synchronization

**User Story**: As a system, I want to automatically synchronize pending data when connectivity is restored, so that members' work is backed up without requiring manual action.

**Success Criteria**:

1. WHEN connectivity is restored THEN the system SHALL detect the restoration
2. WHEN connectivity is restored THEN the system SHALL automatically attempt synchronization
3. WHEN synchronizing THEN the system SHALL display synchronization progress to the member
4. WHEN a sync attempt succeeds THEN the system SHALL refresh backend state and clear pending local data
5. WHEN a sync attempt fails THEN the system SHALL preserve pending data and display error
6. WHEN sync fails THEN the system SHALL provide retry option
7. WHEN uploading pending evidence THEN the system SHALL prevent duplicate submissions
8. WHEN synchronization completes THEN the system SHALL update UI to reflect server state

**Details**:
- Detection: Monitor navigator.onLine or connectivity service
- Automatic: No user action required
- Progress: Show overall sync progress
- Success: Clear local pending data, update UI
- Failure: Preserve data, show message, offer retry
- Deduplication: Compare with existing server data
- State refresh: Fetch latest from backend after sync
- Error messages: Explain sync failures clearly

**References**: Design Section 5 (Sync Orchestration), Section 9 (Conflict Resolution)

---

### Requirement 7: Lost Evidence Handling

**User Story**: As a system, I want to detect when locally referenced evidence is no longer available, so that members know to recapture it.

**Success Criteria**:

1. WHEN evidence is referenced locally but unavailable on device THEN the system SHALL detect this
2. WHEN unavailable evidence is detected THEN the system SHALL inform the member
3. WHEN evidence is lost THEN the system SHALL ask member to recapture
4. WHEN evidence is lost THEN the system SHALL not create placeholder evidence
5. WHEN evidence is lost THEN the system SHALL not mark it as submitted
6. WHEN evidence is missing THEN the system SHALL prevent synchronization of that update
7. WHEN the member re-captures evidence THEN the system SHALL allow resubmission
8. WHEN lost evidence prevents sync THEN the system SHALL explain the reason to member

**Details**:
- Detection: Check evidence file accessibility before sync
- Notification: Clear message explaining what happened
- Recovery: Member must recapture evidence
- No placeholders: Never create fake/empty evidence
- No false submission: Never mark lost as submitted
- Blocking: Lost evidence blocks update sync
- Retry: Once recaptured, can try sync again
- UX: Help member understand and recover

**References**: Design Section 6 (Error Handling), Section 10 (Lost Evidence Recovery)

---

## Technical Architecture

### Service Layer

```typescript
// Evidence operations
uploadEvidence(files: File[], activityId: string): Promise<Evidence[]>
getEvidenceProgress(uploadId: string): Promise<UploadProgress>
getPendingEvidence(activityId: string): Promise<Evidence[]>

// Synchronization
synchronizePending(activityId: string): Promise<SyncResult>
detectLostEvidence(activityId: string): Promise<LostEvidence[]>

// Offline support
storePendingEvidence(evidence: Evidence[]): Promise<void>
retrievePendingEvidence(activityId: string): Promise<Evidence[]>
clearSynchronizedEvidence(activityId: string): Promise<void>
```

### React Query Hooks

```typescript
// Upload management
useEvidenceUpload(activityId: string): UseUploadResult
useUploadProgress(uploadId: string): ProgressResult

// Gallery and viewing
useEvidenceGallery(activityId: string): GalleryResult
usePendingEvidence(activityId: string): PendingResult

// Offline support
useOfflineState(): OfflineState
usePendingSync(activityId: string): SyncState

// Synchronization
useSynchronization(activityId: string): SyncResult
```

### Data Models

```typescript
interface Evidence {
  id?: string                  // Server ID
  local_id: string
  activity_id: string
  file_type: 'photo' | 'video'
  file_name: string
  file_size: number
  mime_type: string
  duration?: number
  upload_status: 'pending' | 'uploading' | 'succeeded' | 'failed'
  progress?: number
  error?: string
  created_at: string
  synchronized_at?: string
}

interface EvidenceLimits {
  max_photos: 10
  max_videos: 2
  max_video_duration: 60
}

interface UploadProgress {
  files: FileProgress[]
  overall: number  // 0-100
  status: 'pending' | 'uploading' | 'completed'
}

interface PendingState {
  pending_updates: ProgressUpdate[]
  pending_evidence: Evidence[]
  is_synced: boolean
  last_sync: string
}
```

### API Endpoints

```
POST /activities/:id/evidence                 Upload evidence
GET /activities/:id/evidence                  Get activity evidence
GET /evidence/:id/progress                    Get upload progress
POST /evidence/sync                           Sync pending evidence
GET /evidence/pending                         Get pending evidence
DELETE /evidence/:id                          Delete evidence
```

---

## Verification Checklist

- [ ] Evidence capture interface displays
- [ ] Camera and gallery selection work
- [ ] Evidence requirements displayed
- [ ] Previews show correctly
- [ ] Evidence limits enforced (10 photos, 2 videos)
- [ ] Video duration validated (60 seconds)
- [ ] Counts display and update
- [ ] Upload progress shows
- [ ] Per-file status displays
- [ ] Failed never shown as succeeded
- [ ] Gallery displays thumbnails
- [ ] Video playback works
- [ ] State indicators display
- [ ] Responsive on mobile
- [ ] Offline state detected
- [ ] Pending data preserved locally
- [ ] Pending state displayed
- [ ] Connectivity restoration detected
- [ ] Automatic sync attempted
- [ ] Sync progress shown
- [ ] Lost evidence detected
- [ ] Member informed of loss
- [ ] No placeholders created
- [ ] No false submissions
- [ ] Recapture possible
- [ ] No TypeScript errors
- [ ] No ESLint errors
- [ ] All tests pass

---

## Dependencies

**Milestone 14 (Member Activities & Progress Tracking)**:
- Progress update operations
- Member dashboard context
- Activity detail integration

**Milestone 13 (Member Activity Features)**:
- Member assignment operations
- Activity detail information
- Member dashboard

**External Services**:
- Device camera access (Web API)
- File system access (Web API)
- IndexedDB (browser storage)
- Connectivity detection (Web API)

---

## Out of Scope

- Advanced image editing
- Bulk operations on evidence
- Evidence analytics
- Evidence sharing
- Automated evidence generation
- AI-based validation
- Evidence expiration

---

**Document Version**: 1.0  
**Last Updated**: August 2, 2026  
**Status**: ✅ Ready for Design & Implementation
