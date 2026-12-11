/**
 * Activity History hooks — contract-compliant read-only queries.
 *
 * These hooks provide access to volunteer activity history (audit log).
 * All operations are read-only; no mutations available.
 */

import { useQuery } from '@tanstack/react-query'
import { activityService } from '@/services/activity-service'
import type { ActivityHistoryResponse } from '@/types/activity'

/**
 * Fetch current member's activity history
 *
 * @example
 * const { data, isLoading, error } = useMemberActivityHistory({
 *   skip: 0,
 *   limit: 50,
 *   sort_order: 'desc'
 * })
 */
export function useMemberActivityHistory(
  params?: {
    skip?: number
    limit?: number
    filter_action?: string
    filter_date_from?: string
    filter_date_to?: string
    sort_by?: 'timestamp' | 'action'
    sort_order?: 'asc' | 'desc'
  },
  options?: {
    enabled?: boolean
  },
) {
  return useQuery<ActivityHistoryResponse, Error>({
    queryKey: ['activity', 'me', params],
    queryFn: () => activityService.getMemberActivityHistory(params),
    enabled: options?.enabled !== false,
    staleTime: 5 * 60 * 1000, // 5 minutes
  })
}

/**
 * Fetch a specific volunteer's activity history (admin only)
 *
 * @param userId - The volunteer's user ID
 *
 * @example
 * const { data, isLoading, error } = useVolunteerActivityHistory(volunteerId, {
 *   skip: 0,
 *   limit: 50
 * })
 */
export function useVolunteerActivityHistory(
  userId: string | null,
  params?: {
    skip?: number
    limit?: number
    filter_action?: string
    filter_date_from?: string
    filter_date_to?: string
    sort_by?: 'timestamp' | 'action'
    sort_order?: 'asc' | 'desc'
  },
  options?: {
    enabled?: boolean
  },
) {
  return useQuery<ActivityHistoryResponse, Error>({
    queryKey: ['activity', 'user', userId, params],
    queryFn: () => activityService.getVolunteerActivityHistory(userId!, params),
    enabled: options?.enabled !== false && userId != null,
    staleTime: 5 * 60 * 1000, // 5 minutes
  })
}

/**
 * Fetch activity history for a specific attendance record
 *
 * @param attendanceId - The attendance record ID (from check-in)
 *
 * @example
 * const { data, isLoading, error } = useAttendanceActivityHistory(attendanceId)
 */
export function useAttendanceActivityHistory(
  attendanceId: string | null,
  params?: {
    skip?: number
    limit?: number
  },
  options?: {
    enabled?: boolean
  },
) {
  return useQuery<ActivityHistoryResponse, Error>({
    queryKey: ['activity', 'attendance', attendanceId, params],
    queryFn: () => activityService.getAttendanceActivityHistory(attendanceId!, params),
    enabled: options?.enabled !== false && attendanceId != null,
    staleTime: 5 * 60 * 1000, // 5 minutes
  })
}
