/**
 * Offline Operations Hooks — Phase 4
 *
 * Hooks for queueing and synchronizing offline operations (CHECK_IN, ACTIVITY_PROGRESS).
 *
 * Usage:
 *   const { queueCheckIn, isPending } = useOfflineCheckIn()
 *   const { sync, isSyncing } = useOfflineSync()
 *   const isOffline = useOfflineState()
 */

import { useState, useCallback } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { generateUUID } from '@/lib/uuid-utils'
import { queueOperation, getPendingOperations } from '@/lib/db/offline-db'
import { syncService } from '@/services/sync-service'
import { useOfflineState, useOnConnectivityChange } from '@/lib/connectivity'
import { logger } from '@/lib/logger'
import type { CheckInPayload, QueuedOperation, ActivityProgressPayload } from '@/types/sync'

/**
 * Hook to queue a CHECK_IN operation for offline synchronization.
 * If online, passes through to the provided online check-in function.
 * If offline, queues the operation locally and resolves immediately.
 *
 * Usage:
 *   const { queue: queueCheckIn, isPending } = useOfflineCheckIn(onlineCheckInFn)
 *   await queueCheckIn({ sessionId, latitude, longitude, gpsAccuracyMeters, photoReference })
 */
export function useOfflineCheckIn(onlineCheckInFn?: () => Promise<any>) {
  const isOffline = useOfflineState()
  const [isPending, setIsPending] = useState(false)

  const queue = useCallback(
    async (payload: CheckInPayload) => {
      if (!isOffline && onlineCheckInFn) {
        // Online: use the provided online check-in function
        setIsPending(true)
        try {
          return await onlineCheckInFn()
        } finally {
          setIsPending(false)
        }
      }

      // Offline: queue the operation
      setIsPending(true)
      try {
        const operation: Omit<QueuedOperation, 'attempt' | 'lastAttemptAt' | 'error'> = {
          operationId: generateUUID(),
          operationType: 'CHECK_IN',
          createdAt: new Date().toISOString(),
          payload,
        }

        const queued = await queueOperation(operation)
        logger.info('CHECK_IN operation queued:', queued.operationId)
        return queued
      } catch (err) {
        logger.error('Failed to queue CHECK_IN operation:', err)
        throw err
      } finally {
        setIsPending(false)
      }
    },
    [isOffline, onlineCheckInFn],
  )

  return { queue, isPending, isOffline }
}

/**
 * Hook to queue an ACTIVITY_PROGRESS operation for offline synchronization.
 * Similar pattern to CHECK_IN.
 *
 * Usage:
 *   const { queue: queueProgress, isPending } = useOfflineActivityProgress(onlineProgressFn)
 */
export function useOfflineActivityProgress(onlineProgressFn?: () => Promise<any>) {
  const isOffline = useOfflineState()
  const [isPending, setIsPending] = useState(false)

  const queue = useCallback(
    async (payload: ActivityProgressPayload) => {
      if (!isOffline && onlineProgressFn) {
        setIsPending(true)
        try {
          return await onlineProgressFn()
        } finally {
          setIsPending(false)
        }
      }

      setIsPending(true)
      try {
        const operation: Omit<QueuedOperation, 'attempt' | 'lastAttemptAt' | 'error'> = {
          operationId: generateUUID(),
          operationType: 'ACTIVITY_PROGRESS',
          createdAt: new Date().toISOString(),
          payload,
        }

        const queued = await queueOperation(operation)
        logger.info('ACTIVITY_PROGRESS operation queued:', queued.operationId)
        return queued
      } catch (err) {
        logger.error('Failed to queue ACTIVITY_PROGRESS operation:', err)
        throw err
      } finally {
        setIsPending(false)
      }
    },
    [isOffline, onlineProgressFn],
  )

  return { queue, isPending, isOffline }
}

/**
 * Hook to synchronize offline operations when connectivity is restored.
 * Automatically syncs when the device comes online.
 *
 * Usage:
 *   useAutoSyncOnReconnect()
 */
export function useAutoSyncOnReconnect() {
  const [hasAttemptedSync, setHasAttemptedSync] = useState(false)

  const { mutate: sync, isPending: isSyncing } = useMutation({
    mutationFn: async () => {
      const response = await syncService.sync()
      return response
    },
    onSuccess: () => {
      logger.info('Offline operations synchronized successfully')
      setHasAttemptedSync(false) // Reset for next potential offline period
    },
    onError: (err) => {
      logger.error('Failed to synchronize offline operations:', err)
    },
  })

  useOnConnectivityChange((isOnline) => {
    if (isOnline && !hasAttemptedSync && !isSyncing) {
      logger.info('Connectivity restored, attempting to sync offline operations')
      setHasAttemptedSync(true)
      sync()
    }
  })

  return { isSyncing }
}

/**
 * Hook for manual control over offline synchronization.
 * Use when you want explicit user control (e.g., "Sync now" button).
 *
 * Usage:
 *   const { trigger: triggerSync, isSyncing } = useSyncTrigger()
 *   <button onClick={() => triggerSync()}>Sync Now</button>
 */
export function useSyncTrigger() {
  const queryClient = useQueryClient()

  const { mutate: trigger, isPending: isSyncing } = useMutation({
    mutationFn: async () => {
      const response = await syncService.sync()
      return response
    },
    onSuccess: () => {
      logger.info('Manual sync completed successfully')
      // Invalidate relevant queries to refresh UI
      queryClient.invalidateQueries({ queryKey: ['attendance'] })
      queryClient.invalidateQueries({ queryKey: ['activities'] })
    },
    onError: (err) => {
      logger.error('Manual sync failed:', err)
    },
  })

  return { trigger, isSyncing }
}

/**
 * Hook to get pending operation count.
 * Useful for displaying sync status in UI.
 *
 * Usage:
 *   const pendingCount = usePendingOperationCount()
 *   {pendingCount > 0 && <p>{pendingCount} operations pending sync</p>}
 */
export function usePendingOperationCount() {
  const [count, setCount] = useState(0)

  const updateCount = useCallback(async () => {
    try {
      const operations = await getPendingOperations()
      setCount(operations.length)
    } catch (err) {
      logger.error('Failed to get pending operation count:', err)
      setCount(0)
    }
  }, [])

  // Update count on mount
  const { useEffect } = require('react')
  useEffect(() => {
    updateCount()
  }, [updateCount])

  return count
}
