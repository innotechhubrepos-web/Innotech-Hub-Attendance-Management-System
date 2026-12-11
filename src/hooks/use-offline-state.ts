/**
 * Offline State Hooks — Milestone 15 Phase 5
 *
 * Hooks for managing offline state and pending evidence.
 */

import { useQuery } from '@tanstack/react-query'
import { useOfflineState } from '@/lib/connectivity'
import { getPendingEvidence } from '@/lib/db/offline-db'

/**
 * Hook to get pending evidence for an activity.
 * Automatically refreshes when offline state changes.
 *
 * Usage:
 *   const { data: pending, isLoading } = usePendingEvidenceQuery(activityId)
 */
export function usePendingEvidenceQuery(
  activityId: string | undefined,
  options?: { enabled?: boolean },
) {
  return useQuery({
    queryKey: ['pending-evidence', activityId],
    queryFn: async () => {
      if (!activityId) return []
      return getPendingEvidence(activityId)
    },
    enabled: !!activityId && (options?.enabled !== false),
    staleTime: 0, // Always fresh
    gcTime: 300000, // 5 minutes
  })
}

/**
 * Export the connectivity hook for use in components.
 * Returns true if offline.
 */
export { useOfflineState }
