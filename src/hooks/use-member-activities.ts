/**
 * React Query hook for fetching member's assigned activities.
 * Milestone 14 — Phase 1: Service Layer & Hooks
 * 
 * Layer 1 Offline Support:
 * - Online: fetches from API and caches in IndexedDB
 * - Offline: returns cached data from IndexedDB
 */

import { useQuery, UseQueryResult } from '@tanstack/react-query'
import { activityManagementService } from '@/services/activity-management-service'
import { storeMemberActivities, getCachedMemberActivities } from '@/lib/db/offline-db'
import { useOfflineState } from '@/lib/connectivity'
import { logger } from '@/lib/logger'
import type { MemberAssignmentListItem } from '@/types/activity'

/**
 * Hook to fetch the authenticated member's assigned activities.
 * Per API Contract: GET /assignments/me — auth header identifies user.
 *
 * Layer 1: Offline fallback support.
 * - Online: fetches from API and caches to IndexedDB
 * - Offline with React Query cache: returns cached data
 * - Offline, cache expired: falls back to IndexedDB
 *
 * @returns React Query result with member assignment list items
 */
export function useMemberActivities(): UseQueryResult<MemberAssignmentListItem[], Error> {
  const isOffline = useOfflineState()

  return useQuery({
    queryKey: ['member-activities'],
    queryFn: async () => {
      try {
        // Online: fetch from API
        logger.info('[useMemberActivities] Fetching from API')
        const activities = await activityManagementService.getMemberAssignments()
        
        // Cache the fetched activities to IndexedDB for offline access
        try {
          await storeMemberActivities(activities)
          logger.info(`[useMemberActivities] Cached ${activities.length} activities to IndexedDB`)
        } catch (cacheErr) {
          logger.warn('[useMemberActivities] Failed to cache activities:', cacheErr)
          // Don't fail the API request if caching fails
        }

        return activities
      } catch (apiErr) {
        // API failed — if offline, try IndexedDB fallback
        if (isOffline) {
          logger.info('[useMemberActivities] API fetch failed, trying IndexedDB fallback')
          const cachedActivities = await getCachedMemberActivities()
          if (cachedActivities && cachedActivities.length > 0) {
            logger.info('[useMemberActivities] Using cached activities from IndexedDB')
            return cachedActivities
          }
        }
        // Re-throw original error (maintains existing error UI)
        throw apiErr
      }
    },
    staleTime: 30_000,
    gcTime: 5 * 60_000,
    retry: 2,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30_000),
  })
}
