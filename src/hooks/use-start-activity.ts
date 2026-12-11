/**
 * React Query mutation hook for starting an activity.
 * Milestone 14 — Phase 1: Service Layer & Hooks
 */

import { useMutation, useQueryClient, UseMutationResult } from '@tanstack/react-query'
import { activityManagementService } from '@/services/activity-management-service'
import { logger } from '@/lib/logger'
import type { Assignment } from '@/types/activity'

/**
 * Hook to start an assigned activity (member only).
 * Transitions status from pending or accepted to in_progress.
 *
 * @param assignmentId - Assignment ID
 * @returns React Query mutation result
 */
export function useStartActivity(
  assignmentId: string,
): UseMutationResult<Assignment, Error, void, unknown> {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: () => activityManagementService.startActivity(assignmentId),
    onSuccess: (data) => {
      // Invalidate related queries to refetch with new state
      queryClient.invalidateQueries({
        queryKey: ['member-activities'],
      })
      queryClient.invalidateQueries({
        queryKey: ['member-assignments'],
      })
      queryClient.invalidateQueries({
        queryKey: ['activity-detail', data.activity_id],
      })
      queryClient.invalidateQueries({
        queryKey: ['activity-progress', data.activity_id],
      })
    },
    onError: (error) => {
      // Error handling - component will show error message
      logger.error('Failed to start activity:', error)
    },
  })
}

