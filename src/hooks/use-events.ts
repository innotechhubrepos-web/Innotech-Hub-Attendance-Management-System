import { useQuery } from '@tanstack/react-query'
import { eventService } from '@/services/event-service'
import type { EventDetail, EventListResponse } from '@/types/event'
import { getSessionById, storeSession } from '@/lib/db/offline-db'
import { useOfflineState } from '@/lib/connectivity'
import { logger } from '@/lib/logger'

/** Fetch the list of sessions (GET /sessions — backend scopes by role). */
export function useEvents() {
  return useQuery<EventListResponse>({
    queryKey: ['events'],
    queryFn: () => eventService.listEvents(),
    refetchInterval: 30000, // Refetch every 30 seconds for admin dashboard
  })
}

/** Fetch a single session's full detail (GET /sessions/{id} — admin only).
 *
 * Layer 1: Offline fallback support.
 * - Online: fetches from API and persists to IndexedDB
 * - Offline with React Query cache: returns cached data
 * - Offline, cache expired: falls back to IndexedDB
 * - Offline, no IndexedDB: maintains existing error behavior
 */
export function useEvent(id: string | null) {
  const isOffline = useOfflineState()

  return useQuery<EventDetail>({
    queryKey: ['event', id],
    queryFn: async () => {
      if (!id) return Promise.reject(new Error('No ID'))

      try {
        // Online: fetch from API
        const session = await eventService.getEvent(id)
        
        // Persist to IndexedDB for offline access
        try {
          await storeSession(session)
          logger.info(`Cached session ${id} for offline access`)
        } catch (cacheErr) {
          logger.warn(`Failed to cache session ${id}:`, cacheErr)
          // Don't fail the API request if caching fails
        }

        return session
      } catch (apiErr) {
        // API failed — if offline, try IndexedDB fallback
        if (isOffline) {
          logger.info(`API fetch failed, trying IndexedDB fallback for session ${id}`)
          const cachedSession = await getSessionById(id)
          if (cachedSession) {
            logger.info(`Using cached session ${id} for offline fallback`)
            // Cast to EventDetail: getSessionById returns Event | EventDetail, but we know
            // the detail endpoint always returns EventDetail (with attendance_records).
            // The offline cache also stores EventDetail when fetched from the detail endpoint.
            return cachedSession as EventDetail
          }
        }
        // Re-throw original error (maintains existing error UI)
        throw apiErr
      }
    },
    enabled: !!id,
    refetchInterval: 15000, // Refetch every 15 seconds for real-time session monitoring
  })
}

