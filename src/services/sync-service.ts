/**
 * Synchronization Service — Phase 4 Offline Operations
 *
 * Handles queueing and synchronizing offline operations with the backend.
 * Per API_contract.md POST /sync:
 * - Accepts deviceId, lastSyncAt, and array of operations
 * - Operations are processed in chronological order
 * - Duplicate operations are ignored (idempotent)
 * - Failed operations remain in queue for retry
 *
 * This service manages the offline operation lifecycle:
 * 1. Queue operations locally when offline
 * 2. Send queued operations to POST /sync when online
 * 3. Mark successful operations as synchronized
 * 4. Mark failed operations for retry with error info
 */

import { api } from '@/lib/api'
import { logger } from '@/lib/logger'
import {
  getPendingOperations,
  markOperationSynchronized,
  markOperationFailed,
} from '@/lib/db/offline-db'
import type { SyncRequest, SyncResponse } from '@/types/sync'

/**
 * Generate or retrieve a stable device ID for this browser/device.
 * Stored in localStorage to maintain consistency across sessions.
 */
export function getOrCreateDeviceId(): string {
  const key = 'ith_device_id'
  let deviceId = localStorage.getItem(key)

  if (!deviceId) {
    // Generate a UUID-like string (not cryptographically secure, but sufficient for device tracking)
    deviceId = `${Date.now()}-${Math.random().toString(36).substring(2, 11)}`
    localStorage.setItem(key, deviceId)
  }

  return deviceId
}

/**
 * Get the last successful sync timestamp from localStorage.
 */
function getLastSyncAt(): string | undefined {
  const lastSync = localStorage.getItem('ith_last_sync_at')
  return lastSync || undefined
}

/**
 * Store the last successful sync timestamp in localStorage.
 */
function setLastSyncAt(timestamp: string): void {
  localStorage.setItem('ith_last_sync_at', timestamp)
}

/**
 * Synchronize all pending offline operations with the backend.
 * Sends all queued operations in a single POST /sync request.
 * Handles per-operation success/failure, updating local state accordingly.
 *
 * @returns SyncResponse with results for each operation
 * @throws Error if sync fails (network error, validation error, etc.)
 */
export async function synchronizeOfflineOperations(): Promise<SyncResponse> {
  try {
    // Get all pending operations from IndexedDB
    const operations = await getPendingOperations()

    // No operations to sync
    if (operations.length === 0) {
      logger.debug('No pending operations to synchronize')
      return {
        processed: 0,
        successful: 0,
        failed: 0,
        lastSyncAt: new Date().toISOString(),
        results: [],
      }
    }

    logger.info(`Synchronizing ${operations.length} offline operations`)

    // Build sync request
    const deviceId = getOrCreateDeviceId()
    const lastSyncAt = getLastSyncAt()

    const request: SyncRequest = {
      deviceId: deviceId as string, // deviceId is stored as string, backend accepts it as UUID
      lastSyncAt,
      operations: operations.map((op) => ({
        operationId: op.operationId,
        operationType: op.operationType,
        createdAt: op.createdAt,
        payload: op.payload,
      })),
    }

    // Send to backend
    const { data } = await api.post<unknown>('/sync', request)

    // Parse and validate response
    const response = data as SyncResponse

    logger.info(`Sync completed: ${response.successful}/${response.processed} successful`)

    // Process results: update local queue state for each operation
    for (const result of response.results) {
      if (result.status === 'SUCCESS' || result.status === 'DUPLICATE' || result.status === 'ALREADY_SYNCHRONIZED') {
        // Successfully processed by backend (or was already processed)
        // Remove from local queue
        try {
          await markOperationSynchronized(result.operationId)
        } catch (err) {
          logger.error(`Failed to remove synchronized operation ${result.operationId}:`, err)
        }
      } else if (result.status === 'FAILED') {
        // Failed operation - keep in queue for retry
        try {
          await markOperationFailed(result.operationId, result.reason || 'Unknown error')
        } catch (err) {
          logger.error(`Failed to mark operation ${result.operationId} as failed:`, err)
        }
      }
    }

    // Update last sync timestamp
    setLastSyncAt(response.lastSyncAt)

    return response
  } catch (err) {
    const errorMsg = err instanceof Error ? err.message : String(err)
    logger.error('Offline synchronization failed:', errorMsg)
    throw err
  }
}

/**
 * Synchronization service API.
 * Provides high-level operations for managing offline sync.
 */
export const syncService = {
  /**
   * Queue an offline operation for later synchronization.
   * Note: This is a placeholder. Actual queueing is done via offline-db directly
   * or through hooks like useOfflineCheckIn.
   *
   * The sync service focuses on synchronizing already-queued operations.
   */
  async sync(): Promise<SyncResponse> {
    return synchronizeOfflineOperations()
  },

  /**
   * Get the device ID for this browser.
   */
  getDeviceId(): string {
    return getOrCreateDeviceId()
  },

  /**
   * Get pending operation count without syncing.
   */
  async getPendingCount(): Promise<number> {
    const operations = await getPendingOperations()
    return operations.length
  },
}
