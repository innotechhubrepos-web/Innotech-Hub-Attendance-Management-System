/**
 * React Query hook for fetching member's activity history.
 * Milestone 14 — Phase 1: Service Layer & Hooks
 */

import { useQuery, UseQueryResult } from '@tanstack/react-query'
import { activityManagementService } from '@/services/activity-management-service'

export interface ActivityHistoryResponse {
  items: Array<{
    id: string
    activity_id: string
    activity_title: string
    category: string
    activity_type: string
    title: string
    description: string
    timestamp: string
    metadata?: Record<string, unknown>
  }>
  total: number
  skip: number
  limit: number
}

export interface ActivityHistoryFilters {
  skip?: number
  limit?: number
  category?: string
  start_date?: string
  end_date?: string
}

/**
 * Hook to fetch member's complete activity history.
 *
 * @param userId - User ID of the member
 * @param filters - Optional filters (pagination, category, date range)
 * @returns React Query result with activity history
 */
export function useActivityHistory(
  userId: string,
  filters?: ActivityHistoryFilters,
): UseQueryResult<ActivityHistoryResponse, Error> {
  return useQuery({
    queryKey: ['activity-history', userId, filters],
    queryFn: () => activityManagementService.getActivityHistory(userId, filters),
    staleTime: 30_000, // 30 seconds
    gcTime: 5 * 60_000, // 5 minutes
    retry: 2,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30_000),
    enabled: !!userId, // Only run if userId exists
  })
}
