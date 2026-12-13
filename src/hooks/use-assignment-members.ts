/**
 * Hook to fetch members for assignment dialog
 *
 * Stage 5 D4: Loads member options for the assignment dialog, with loading/error states.
 * Queries GET /members endpoint with pagination and search support.
 */

import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { logger } from '@/lib/logger'

export interface AssignmentMember {
  id: string
  full_name: string
  email: string
}

/**
 * Fetch system members available for assignment with pagination and search.
 *
 * Uses GET /members endpoint (admin-only endpoint that returns all members).
 * Supports pagination (default 20 per page, max 100) and search filtering.
 * This enables assignment to any activity, including those with zero prior assignments.
 *
 * @param activityId Activity ID (used for cache key, doesn't affect query)
 * @param page Page number (1-indexed) for pagination
 * @param limit Items per page (default 20, max 100)
 * @param search Optional search string (searches name and email)
 */
export function useAssignmentMembers(
  activityId: string | undefined,
  page: number = 1,
  limit: number = 20,
  search: string = ''
) {
  // Convert 1-indexed page to 0-indexed skip for API
  const skip = Math.max(0, (page - 1) * limit)

  return useQuery({
    queryKey: ['assignment-members', activityId, page, limit, search],
    queryFn: async () => {
      if (!activityId) return { items: [], pagination: null }

      try {
        const params: Record<string, any> = {
          skip,
          limit
        }

        // Add search parameter if provided
        if (search && search.trim()) {
          params.search = search.trim()
        }

        const response = await api.get<{
          success: boolean
          message: string
          data: {
            items: Array<{
              id: string
              full_name: string
              email: string
            }>
            pagination: {
              skip: number
              limit: number
              total_records: number
              total_pages: number
            }
          }
        }>('/members', { params })

        const { items, pagination } = response.data?.data || { items: [], pagination: null }

        return { items, pagination }
      } catch (error) {
        logger.error('Failed to fetch assignment members:', error)
        throw error
      }
    },
    enabled: !!activityId,
    staleTime: 60000, // 1 minute
    gcTime: 300000, // 5 minutes (cache time)
    retry: 1,
  })
}
