# Design Document — Milestone 15: Evidence & Offline Synchronization

**Version**: 1.0  
**Status**: Complete  
**Date**: August 2, 2026  

---

## Table of Contents

1. High-Level Architecture
2. Component Architecture
3. Data Flow & Offline Strategy
4. Service Layer Design
5. React Query Strategy
6. Offline & Synchronization
7. Error Handling
8. UI/UX Considerations
9. Implementation Notes

---

## 1. High-Level Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────┐
│              EVIDENCE & OFFLINE LAYER                       │
│              (Milestone 15)                                 │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │         Evidence Capture & Gallery                  │  │
│  │  - EvidenceCapture (photos, videos)                 │  │
│  │  - EvidenceGallery (view, preview)                  │  │
│  │  - UploadProgress (track uploads)                   │  │
│  └──────────────────────────────────────────────────────┘  │
│                           │                                 │
│  ┌─────────────────────────▼──────────────────────────┐   │
│  │       Offline & Synchronization Layer              │   │
│  │  - OfflinePendingState (local storage)             │   │
│  │  - SyncOrchestration (auto sync)                   │   │
│  │  - ConnectivityDetection (online/offline)          │   │
│  └──────────────────────────────────────────────────────┘  │
│                           │                                 │
│  ┌─────────────────────────▼──────────────────────────┐   │
│  │         React Query (Data Management)              │   │
│  │  - useEvidenceUpload                               │   │
│  │  - useOfflineState                                 │   │
│  │  - useSynchronization                              │   │
│  └──────────────────────────────────────────────────────┘  │
│                           │                                 │
│  ┌─────────────────────────▼──────────────────────────┐   │
│  │        Evidence & Sync Service                     │   │
│  │  - uploadEvidence                                  │   │
│  │  - synchronizePending                              │   │
│  │  - detectLostEvidence                              │   │
│  └──────────────────────────────────────────────────────┘  │
│                           │                                 │
│  ┌─────────────────────────▼──────────────────────────┐   │
│  │      Local Storage & Backend APIs                 │   │
│  │  - IndexedDB (pending evidence)                    │   │
│  │  - Backend APIs (upload, sync)                     │   │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### Key Principles

1. **Offline-First Approach** — Store locally, sync when possible
2. **No Data Loss** — Preserve evidence until confirmed synced
3. **Backend Authoritative** — Server validation is final
4. **Transparent to User** — Simple, clear offline indicators
5. **Automatic Recovery** — Sync without user intervention
6. **Conflict-Free** — Prevent duplicates and lost data

---

## 2. Component Architecture

### Pages & Components

#### Activity Detail Enhancement
```typescript
interface MemberActivityDetailPageEnhancements {
  // Add to existing page
  evidenceSection: {
    gallery: EvidenceGalleryComponent
    captureButton: ButtonComponent
    offlineIndicator: OfflinePendingIndicatorComponent
  }
}
```

#### New Components

**EvidenceCapture**
```typescript
interface EvidenceCaptureProps {
  activityId: string
  onCaptureStart?: () => void
  onCaptureComplete?: () => void
  onError?: (error: Error) => void
}

// Features:
// - Camera capture (photo/video)
// - Gallery selection
// - File picker
// - Requirements display
// - Previews of selected items
// - Limit enforcement
// - Upload initiation
```

**EvidenceGallery**
```typescript
interface EvidenceGalleryProps {
  evidence: Evidence[]
  isLoading?: boolean
  error?: Error | null
  onRetry?: () => void
}

// Features:
// - Photo thumbnails
// - Video thumbnails with duration
// - Fullscreen viewing
// - Video playback
// - State indicators (synced, pending, failed)
// - Responsive grid layout
// - Accessible controls
```

**UploadProgress**
```typescript
interface UploadProgressProps {
  files: FileProgress[]
  overall: number
  isUploading: boolean
  onRetry?: (fileId: string) => void
}

// Features:
// - Per-file progress bars
// - Overall progress
// - Status indicators
// - Retry buttons
// - Failed vs succeeded distinction
```

**OfflinePendingIndicator**
```typescript
interface OfflinePendingIndicatorProps {
  isOffline: boolean
  hasPending: boolean
  pendingCount?: number
  isSyncing?: boolean
}

// Features:
// - Offline badge
// - Pending count
// - Sync in progress spinner
// - Clear messaging
```

**EvidencePreview**
```typescript
interface EvidencePreviewProps {
  evidence: Evidence
  onRemove?: () => void
  isRemoving?: boolean
}

// Features:
// - Photo thumbnail or video thumbnail
// - Remove button (before upload)
// - Loading state
// - Error display
```

---

## 3. Data Flow & Offline Strategy

### Flow 1: Evidence Capture Online

```
User clicks "Add Evidence"
         ↓
EvidenceCapture component shows
         ↓
User selects camera/gallery/file
         ↓
Selected items previewed
         ↓
Limits validated client-side
         ↓
If valid, show submit button
         ↓
User clicks submit
         ↓
useEvidenceUpload mutation triggered
         ↓
POST /activities/:id/evidence {files}
         ↓
Backend stores evidence, returns metadata
         ↓
React Query invalidates evidence gallery
         ↓
Gallery displays with new items
         ↓
Items show "synchronized" state
```

### Flow 2: Evidence Capture Offline

```
User clicks "Add Evidence"
         ↓
EvidenceCapture component shows (offline badge displayed)
         ↓
User selects camera/gallery/file
         ↓
Selected items previewed
         ↓
Limits validated client-side
         ↓
User clicks submit
         ↓
Files stored to IndexedDB locally
         ↓
Evidence marked as "pending"
         ↓
"Pending synchronization" indicator shows
         ↓
Gallery displays with new items as "pending"
         ↓
Connectivity detection monitors network
```

### Flow 3: Automatic Synchronization

```
Connectivity restored (detected via onLine event)
         ↓
useSynchronization hook detects change
         ↓
Retrieves pending evidence from IndexedDB
         ↓
Synchronization begins (progress shown)
         ↓
For each pending evidence:
  - Upload file to backend
  - Backend confirms and stores
  - Mark as succeeded
         ↓
All pending uploaded successfully
         ↓
React Query invalidates evidence gallery
         ↓
Gallery displays with new items as "synchronized"
         ↓
IndexedDB cleared of synced evidence
         ↓
Member notified of successful sync
```

### Flow 4: Sync Failure & Retry

```
Connectivity restored
         ↓
Sync attempt begins
         ↓
Upload fails (network error, server error, etc.)
         ↓
Evidence marked as "failed"
         ↓
Error message shown to member
         ↓
Retry button available
         ↓
Member clicks retry
         ↓
Upload reattempted
         ↓
If succeeds → marked "synchronized"
If fails again → retry option available
```

### Flow 5: Lost Evidence Detection

```
Sync attempt begins
         ↓
Check pending evidence file availability
         ↓
Evidence file not found locally
         ↓
Evidence marked as "lost"
         ↓
Member notified: "Evidence no longer available, please recapture"
         ↓
Sync blocked for this update
         ↓
Member clicks "Recapture"
         ↓
Evidence capture interface opens
         ↓
Member captures replacement evidence
         ↓
Sync reattempted with new evidence
```

---

## 4. Service Layer Design

### Evidence Service Extension

```typescript
/**
 * Upload evidence files for an activity
 * Tracks progress per file
 * Handles failures gracefully
 */
async uploadEvidence(
  activityId: string,
  files: File[],
  onProgress?: (progress: UploadProgress) => void
): Promise<Evidence[]> {
  // Validate file sizes, counts, durations
  // Create FormData with all files
  // POST to /activities/:id/evidence
  // Track per-file progress
  // Return server metadata
}

/**
 * Get upload progress for ongoing upload
 */
async getEvidenceProgress(uploadId: string): Promise<UploadProgress> {
  // Query server for upload status
  // Return overall and per-file progress
}

/**
 * Retrieve pending evidence from local storage
 */
async getPendingEvidence(activityId: string): Promise<Evidence[]> {
  // Query IndexedDB
  // Return all pending items
}

/**
 * Synchronize pending evidence with backend
 * Handles failures, duplicates, lost evidence
 */
async synchronizePending(activityId: string): Promise<SyncResult> {
  // Get pending evidence from IndexedDB
  // Check file availability
  // Upload each file
  // Handle failures
  // Return sync results
}

/**
 * Detect evidence that is no longer available
 */
async detectLostEvidence(activityId: string): Promise<LostEvidence[]> {
  // Get pending evidence from IndexedDB
  // Check file accessibility
  // Return list of lost items
}

/**
 * Store pending evidence locally
 */
async storePendingEvidence(evidence: Evidence[]): Promise<void> {
  // Store to IndexedDB
  // Index by activity_id
  // Preserve all metadata
}

/**
 * Clear synchronized evidence from local storage
 */
async clearSynchronizedEvidence(activityId: string): Promise<void> {
  // Remove from IndexedDB
  // Only clear succeeded items
  // Preserve failed items for retry
}
```

---

## 5. React Query Strategy

### Hook Pattern

```typescript
/**
 * Upload evidence with progress tracking
 */
export function useEvidenceUpload(activityId: string) {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (files: File[]) => 
      evidenceService.uploadEvidence(activityId, files),
    onSuccess: (data) => {
      // Invalidate gallery
      queryClient.invalidateQueries({ 
        queryKey: ['evidence-gallery', activityId] 
      })
      // Clear pending
      queryClient.setQueryData(
        ['pending-evidence', activityId],
        []
      )
    },
    onError: (error) => {
      // Error handling in component
    }
  })
}

/**
 * Get pending evidence from local storage
 */
export function usePendingEvidence(activityId: string) {
  return useQuery({
    queryKey: ['pending-evidence', activityId],
    queryFn: () => evidenceService.getPendingEvidence(activityId),
    staleTime: 0, // Always fresh
    gcTime: 5 * 60_000,
  })
}

/**
 * Detect online/offline state
 */
export function useOfflineState() {
  const [isOnline, setIsOnline] = useState(navigator.onLine)
  
  useEffect(() => {
    const handleOnline = () => setIsOnline(true)
    const handleOffline = () => setIsOnline(false)
    
    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)
    
    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [])
  
  return !isOnline
}

/**
 * Synchronize pending evidence
 */
export function useSynchronization(activityId: string) {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: () => 
      evidenceService.synchronizePending(activityId),
    onSuccess: () => {
      // Invalidate gallery
      queryClient.invalidateQueries({ 
        queryKey: ['evidence-gallery', activityId] 
      })
      // Clear pending
      queryClient.setQueryData(
        ['pending-evidence', activityId],
        []
      )
    }
  })
}
```

---

## 6. Offline & Synchronization

### Offline Storage Strategy

**IndexedDB Schema:**
```typescript
// Store: pending_evidence
{
  keyPath: 'local_id',
  indexes: [
    { name: 'activity_id', keyPath: 'activity_id' },
    { name: 'created_at', keyPath: 'created_at' }
  ]
}

// Store: pending_updates
{
  keyPath: 'local_id',
  indexes: [
    { name: 'activity_id', keyPath: 'activity_id' },
    { name: 'status', keyPath: 'status' }
  ]
}
```

### Connectivity Detection

```typescript
// Monitor changes
const isOffline = !navigator.onLine

// Listen for online/offline events
window.addEventListener('online', () => {
  // Trigger sync
  triggerSynchronization()
})

window.addEventListener('offline', () => {
  // Show offline indicator
  showOfflineIndicator()
})

// Periodic check (fallback)
setInterval(() => {
  checkConnectivity()
}, 5000)
```

### Synchronization Orchestration

```typescript
async function synchronizeAll() {
  const pending = await getPendingUpdates()
  const syncResults = []
  
  for (const update of pending) {
    try {
      // Upload evidence first
      const evidence = update.pending_evidence
      if (evidence.length > 0) {
        // Check lost evidence
        const lostEvidence = await detectLostEvidence()
        if (lostEvidence.length > 0) {
          // Mark as lost, block sync
          await markAsLost(lostEvidence)
          continue
        }
        
        // Upload all evidence
        await uploadEvidence(evidence)
      }
      
      // Then submit progress update
      await submitProgress(update)
      
      // Mark as synced
      await markAsSynced(update)
      
      syncResults.push({ id: update.id, status: 'success' })
    } catch (error) {
      // Preserve for retry
      syncResults.push({ id: update.id, status: 'failed', error })
    }
  }
  
  return syncResults
}
```

---

## 7. Error Handling

### Error Categories

```typescript
// Network errors
- Connection timeout
- DNS failure
- Network unreachable

// Upload errors
- File too large
- Invalid file format
- Backend validation failure
- Storage quota exceeded

// Storage errors
- IndexedDB quota exceeded
- Cannot access file system
- Corrupted local data

// Sync errors
- Duplicate detected
- Lost evidence
- Backend rejection
- Sync conflicts
```

### Recovery Strategies

```typescript
// Network errors → Auto-retry with exponential backoff
// Upload errors → Show message, allow retry
// Storage errors → Clear cache, retry
// Sync errors → Show clear message, block sync, require action
```

---

## 8. UI/UX Considerations

### Loading States

```typescript
// Capture loading
- Camera permission prompt
- File selection dialog
- Upload starting

// Upload loading
- Per-file progress bar
- Overall progress bar
- Animated dots

// Sync loading
- "Syncing..." spinner
- Pending count display
```

### Empty States

```typescript
// No evidence
- "No evidence submitted yet"
- "Add evidence" button
- Icon

// No pending
- Clear display
- No pending indicator
```

### Error States

```typescript
// Upload failed
- "Failed to upload evidence"
- Filename and reason
- Retry button

// Sync failed
- "Sync failed: [reason]"
- "Retry now" button
- Lost evidence message

// Lost evidence
- "Evidence no longer available"
- "Recapture evidence" button
- Explanation
```

### Offline Indicators

```typescript
// Offline badge
- Small indicator in corner
- "Offline - work will sync when connected"

// Pending badge
- On each pending item
- "Pending synchronization"

// Sync in progress
- Spinner
- "Syncing... X of Y files"
```

### Responsive Design

```typescript
// Mobile (320px - 640px)
- Single column gallery
- Full-width capture interface
- Large touch targets

// Tablet (640px - 1024px)
- Two column gallery
- Proper spacing
- Touch-friendly

// Desktop (1024px+)
- Three+ column gallery
- Larger previews
- Full-screen viewing
```

---

## 9. Implementation Notes

### File Structure

```
src/
├── pages/member/
│   ├── MemberActivityDetailPage.tsx (enhanced)
│   └── evidence/
│       ├── EvidenceCapture.tsx
│       ├── EvidenceGallery.tsx
│       └── UploadProgress.tsx
├── components/
│   ├── evidence/
│   │   ├── EvidencePreview.tsx
│   │   ├── OfflinePendingIndicator.tsx
│   │   └── SyncStatus.tsx
│   └── ...
├── hooks/
│   ├── use-evidence-upload.ts (new)
│   ├── use-offline-state.ts (new)
│   ├── use-synchronization.ts (new)
│   ├── use-pending-evidence.ts (new)
│   └── ...
├── services/
│   └── evidence-service.ts (new)
├── lib/
│   ├── db/
│   │   └── offline-db.ts (IndexedDB)
│   ├── connectivity.ts (online/offline detection)
│   └── ...
└── types/
    └── evidence.ts (new types)
```

### Type Definitions

```typescript
// New types in types/evidence.ts
interface Evidence {
  id?: string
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

interface UploadProgress {
  files: FileProgress[]
  overall: number
  status: 'pending' | 'uploading' | 'completed'
}

interface FileProgress {
  fileId: string
  fileName: string
  progress: number
  status: 'pending' | 'uploading' | 'succeeded' | 'failed'
  error?: string
}

interface PendingState {
  pending_updates: ProgressUpdate[]
  pending_evidence: Evidence[]
  is_synced: boolean
  last_sync: string
}

interface SyncResult {
  success: boolean
  synced: number
  failed: number
  lostEvidence: number
  errors: SyncError[]
}
```

### API Integration

```typescript
// All requests go through centralized api client
import { api } from '@/lib/api'

// Evidence upload
POST /activities/:id/evidence
  Request: FormData with files
  Response: { evidence: Evidence[] }

// Get evidence
GET /activities/:id/evidence
  Response: { evidence: Evidence[] }

// Get upload progress
GET /evidence/:uploadId/progress
  Response: { progress: UploadProgress }

// Sync pending
POST /evidence/sync
  Request: { pending: Evidence[] }
  Response: { synced: Evidence[], failed: SyncError[] }
```

### Testing Strategy

```typescript
// Unit Tests
- Component render tests
- Hook tests
- Service method tests
- Utility function tests

// Integration Tests
- Upload flow
- Offline-to-online transition
- Sync orchestration
- Lost evidence detection

// E2E Tests
- Complete evidence workflow
- Offline capture + sync
- Failed sync + retry
```

---

## Summary

Milestone 15 adds offline-capable evidence capture with automatic synchronization. The architecture separates concerns between capture (EvidenceCapture), display (EvidenceGallery), offline management (IndexedDB + local state), and synchronization (sync service). All operations are non-blocking, preserving user experience and preventing data loss.

---

**Document Version**: 1.0  
**Status**: ✅ Ready for Implementation  
**Last Updated**: August 2, 2026
