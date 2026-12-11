/**
 * Offline Synchronization Types — Phase 4
 *
 * Defines types for queueing and synchronizing operations when offline.
 * Supports CHECK_IN, ACTIVITY_PROGRESS, and future operation types.
 *
 * Per API_contract.md POST /sync:
 * - Each operation has operationId (UUID), operationType, createdAt, and payload
 * - Operations are processed in chronological order
 * - Duplicate operations are ignored by the backend
 * - Failed operations remain queued for retry
 */

/**
 * Supported offline operation types.
 * Must match backend operationType values.
 */
export type OperationType = 'CHECK_IN' | 'ACTIVITY_PROGRESS'

/**
 * CHECK_IN operation payload.
 * References a pre-uploaded photo by ID rather than including file bytes.
 */
export interface CheckInPayload {
  sessionId: string
  latitude: number
  longitude: number
  gpsAccuracyMeters: number
  photoReference: string // Pre-uploaded attendance photo ID
}

/**
 * ACTIVITY_PROGRESS operation payload.
 */
export interface ActivityProgressPayload {
  assignmentId: string
  title: string
  description: string
}

/**
 * Union of all operation payloads.
 */
export type OperationPayload = CheckInPayload | ActivityProgressPayload

/**
 * A pending offline operation queued for synchronization.
 * Stored in IndexedDB and sent to POST /sync when online.
 */
export interface QueuedOperation {
  operationId: string // UUID string
  operationType: OperationType
  createdAt: string // ISO-8601 timestamp
  payload: OperationPayload
  attempt: number // Retry count
  lastAttemptAt?: string // ISO-8601 timestamp of last failed attempt
  error?: string // Error message from last attempt
}

/**
 * Result from backend after syncing a single operation.
 */
export interface SyncOperationResult {
  operationId: string // UUID string
  status: 'SUCCESS' | 'FAILED' | 'DUPLICATE' | 'ALREADY_SYNCHRONIZED'
  reason?: string
  errorCode?: string
}

/**
 * Full response from POST /sync.
 */
export interface SyncResponse {
  processed: number
  successful: number
  failed: number
  lastSyncAt: string // ISO-8601 timestamp
  results: SyncOperationResult[]
}

/**
 * Request body for POST /sync.
 * Built from locally queued operations.
 */
export interface SyncRequest {
  deviceId: string // UUID string or device identifier
  lastSyncAt?: string // ISO-8601 timestamp from previous sync
  operations: Array<{
    operationId: string // UUID string
    operationType: OperationType
    createdAt: string
    payload: OperationPayload
  }>
}

/**
 * Query result for sync status.
 */
export interface SyncStatus {
  status: 'ONLINE' | 'OFFLINE'
  syncState: 'IDLE' | 'IN_PROGRESS' | 'ERROR'
  lastSuccessfulSyncAt?: string
  pendingOperations: number
  failedOperations: number
  isSynchronizationInProgress: boolean
  lastSynchronization?: {
    startedAt: string
    completedAt: string
    processedOperations: number
    successfulOperations: number
    failedOperations: number
  }
}
