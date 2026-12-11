/**
 * Evidence Types — Milestone 15: Evidence & Offline Synchronization
 *
 * Defines types for evidence capture, upload, gallery display, and offline pending state.
 * Evidence includes photos and videos submitted as proof of work completion.
 */

/**
 * Evidence file type classification.
 */
export type EvidenceFileType = 'photo' | 'video'

/**
 * Evidence upload status lifecycle.
 */
export type UploadStatus = 'pending' | 'uploading' | 'succeeded' | 'failed'

/**
 * Evidence submission record.
 * Represents a single photo or video submitted as evidence.
 */
export interface Evidence {
  id?: string // Server ID (absent if pending/failed)
  local_id: string // Client-side unique identifier
  assignment_id?: string // Present for pending items; server responses do not include it
  file_type: EvidenceFileType
  file_name: string
  file_size: number // bytes
  mime_type: string
  url?: string // URL to access the file (when synchronized)
  duration?: number // Video duration in seconds
  upload_status: UploadStatus
  progress?: number // 0-100
  error?: string // Error message if failed
  created_at: string // ISO 8601
  synchronized_at?: string // ISO 8601, present if succeeded
}

/**
 * File to be captured or uploaded.
 * Represents a File object with metadata and progress tracking.
 */
export interface FileToUpload {
  local_id: string
  file: File
  preview_url: string // Data URL for display
  duration?: number // Video duration in seconds
  upload_status: UploadStatus
  progress: number // 0-100
  error?: string
}

/**
 * Upload progress information.
 */
export interface UploadProgress {
  files: FileProgress[]
  overall: number // 0-100
  status: 'pending' | 'uploading' | 'completed'
  current_file?: string
}

/**
 * Per-file upload progress.
 */
export interface FileProgress {
  file_id: string
  file_name: string
  progress: number // 0-100
  status: UploadStatus
  error?: string
}

/**
 * Evidence limits for validation.
 */
export interface EvidenceLimits {
  max_photos: number // 10
  max_videos: number // 2
  max_video_duration: number // 60 seconds
}

/**
 * Pending state information.
 * Represents locally stored data waiting for synchronization.
 */
export interface PendingState {
  pending_evidence: Evidence[]
  is_synced: boolean
  last_sync?: string // ISO 8601
}

/**
 * Synchronization result.
 *
 * `synced_ids` / `failed_ids` carry the *identity* of each record rather than
 * only a count. Callers must use these to decide what to evict from local
 * storage — inferring identity from `synced_count` (e.g. `slice(0, n)`) deletes
 * the wrong records as soon as one batch fails, losing unsynced evidence.
 */
export interface SyncResult {
  success: boolean
  synced_count: number
  failed_count: number
  lost_evidence_count: number
  errors: SyncError[]
  /** local_id of every record confirmed uploaded. Safe to delete locally. */
  synced_ids: string[]
  /** local_id of every record that failed. Must be retained for retry. */
  failed_ids: string[]
}

/**
 * Synchronization error.
 */
export interface SyncError {
  file_id: string
  file_name: string
  reason: string
  is_lost?: boolean
}

/**
 * Evidence validation result.
 */
export interface ValidationResult {
  valid: boolean
  errors: ValidationError[]
}

/**
 * Validation error.
 */
export interface ValidationError {
  file_name: string
  reason: string
  code: 'FILE_TOO_LARGE' | 'INVALID_FORMAT' | 'VIDEO_TOO_LONG' | 'LIMIT_EXCEEDED' | 'UNKNOWN'
}

/**
 * Pending evidence record stored in IndexedDB (Issue #2 Fix).
 * Includes the actual file Blob for offline storage.
 */
export interface PendingEvidenceRecord {
  local_id: string
  assignment_id: string
  file: Blob // The actual file bytes
  file_name: string
  file_type: EvidenceFileType
  mime_type: string
  file_size: number
  duration?: number // Video duration in seconds
  upload_status: UploadStatus
  error?: string
  created_at: string // ISO 8601
  progress?: number // 0-100
}
