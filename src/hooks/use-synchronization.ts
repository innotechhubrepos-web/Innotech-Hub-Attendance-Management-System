/**
 * Synchronization Hook — Milestone 15 Phase 6 + Issue #2 Fix
 *
 * Handles automatic synchronization of pending data when connectivity is restored.
 * Now properly uploads file bytes, not just metadata.
 */

import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { evidenceService } from '@/services/evidence-service'
import { useOnConnectivityChange } from '@/lib/connectivity'
import { logger } from '@/lib/logger'
import {
  getPendingEvidenceWithBlob,
  deletePendingEvidence,
} from '@/lib/db/offline-db'
import type { SyncResult } from '@/types/evidence'

/**
 * Synchronization mutation hook (Issue #2 Fix).
 * Syncs pending evidence with actual file bytes when connectivity is restored.
 *
 * Usage:
 *   const { mutate: sync, isPending: isSyncing } = useSynchronization(assignmentId)
 */
export function useSynchronization(assignmentId: string | undefined) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async () => {
      if (!assignmentId) throw new Error('Activity ID required')

      // Get pending evidence WITH Blob data (Issue #2 Fix)
      const pending = await getPendingEvidenceWithBlob(assignmentId)
      if (pending.length === 0) {
        return {
          success: true,
          synced_count: 0,
          failed_count: 0,
          lost_evidence_count: 0,
          errors: [],
          synced_ids: [],
          failed_ids: [],
        } as SyncResult
      }

      // Sync pending evidence with actual file bytes (Issue #2 Fix)
      const result = await evidenceService.synchronizePendingWithFiles(pending)

      // Evict ONLY the records the server confirmed. We delete by explicit
      // local_id — never by positional slicing off a count, which would drop
      // still-unsynced evidence whenever a batch partially fails.
      //
      // Lost records (bytes gone, is_lost) are also evicted: they can never be
      // uploaded, so retaining them would leave a permanent phantom "pending"
      // item. The member has already been told to capture them again.
      const lostIds = result.errors.filter((e) => e.is_lost).map((e) => e.file_id)
      for (const localId of [...result.synced_ids, ...lostIds]) {
        try {
          await deletePendingEvidence(localId)
        } catch (error) {
          logger.error(`Failed to delete evidence ${localId}:`, error)
        }
      }

      return result
    },
    onSuccess: () => {
      // Invalidate evidence gallery query
      queryClient.invalidateQueries({
        queryKey: ['evidence-gallery', assignmentId],
      })

      // Clear pending evidence from cache
      queryClient.setQueryData(['pending-evidence', assignmentId], [])
    },
    onError: (error: unknown) => {
      logger.error('Synchronization failed:', error)
    },
  })
}

/**
 * Hook to trigger automatic sync when connectivity changes.
 * Call this at app level to automatically sync when user comes back online.
 *
 * Usage:
 *   useAutoSyncOnConnect(assignmentId)
 */
export function useAutoSyncOnConnect(assignmentId: string | undefined) {
  const [hasAttemptedSync, setHasAttemptedSync] = useState(false)
  const { mutate: sync, isPending: isSyncing } = useSynchronization(assignmentId)

  useOnConnectivityChange((isOnline) => {
    if (isOnline && !hasAttemptedSync && !isSyncing && assignmentId) {
      setHasAttemptedSync(true)
      sync()
    }
  })

  return { isSyncing }
}

/**
 * Manual trigger to sync pending data.
 * Use when you want explicit user control over sync.
 *
 * Usage:
 *   const sync = useSyncTrigger()
 *   sync(assignmentId)
 */
export function useSyncTrigger() {
  const [assignmentId, setActivityId] = useState<string | undefined>(undefined)
  const { mutate: sync, isPending: isSyncing } = useSynchronization(assignmentId)

  const triggerSync = (id: string) => {
    setActivityId(id)
    sync()
  }

  return { triggerSync, isSyncing }
}

