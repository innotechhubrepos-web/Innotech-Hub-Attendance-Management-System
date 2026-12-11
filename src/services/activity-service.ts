/**
 * Activity History Service â€” per API_contract.md â†’ Activity History.
 *
 * Activity History is a READ-ONLY audit log of volunteer actions and events.
 * Endpoints: GET /activity/me, GET /activity/{user_id}, GET /activity/attendance/{attendanceId}
 *
 * Contract defines activity types as event history: CHECK_IN, CHECK_OUT, LEFT,
 * RETURNED, EMERGENCY_TICKET_CREATED, ACTIVITY_ASSIGNED, ACTIVITY_COMPLETED, etc.
 *
 * This service provides read-only access to volunteer activity history for audit,
 * reporting, and compliance purposes.
 */

import { api } from '@/lib/api'
import type { ActivityHistoryItem, ActivityHistoryResponse } from '@/types/activity'

/**
 * âœ… Contract-compliant Activity History service.
 * All endpoints per API_contract.md â†’ Activity History module.
 */
export const activityService = {
  /**
   * GET /activity/me
   * Retrieve the current logged-in member's complete activity history.
   *
   * @returns {ActivityHistoryResponse} Array of activity history events
   *
   * Example:
   * [
   *   { id: "act_1", timestamp: "2024-07-28T10:30:00Z", action: "CHECK_IN", session_id: "sess_1", session_title: "Morning Event" },
   *   { id: "act_2", timestamp: "2024-07-28T12:00:00Z", action: "CHECK_OUT", session_id: "sess_1", session_title: "Morning Event" },
   *   { id: "act_3", timestamp: "2024-07-28T14:15:00Z", action: "EMERGENCY_TICKET_CREATED", reason: "Medical emergency", approved_at: "2024-07-28T14:20:00Z" }
   * ]
   */
  async getMemberActivityHistory(
    params?: {
      skip?: number
      limit?: number
      filter_action?: string
      filter_date_from?: string
      filter_date_to?: string
      sort_by?: 'timestamp' | 'action'
      sort_order?: 'asc' | 'desc'
    },
  ): Promise<ActivityHistoryResponse> {
    const { data } = await api.get<ActivityHistoryResponse>('/activity/me', { params })
    return data
  },

  /**
   * GET /activity/{user_id}
   * Retrieve another volunteer's activity history (admin only).
   *
   * @param {string} userId - The volunteer's user ID
   * @returns {ActivityHistoryResponse} Array of activity history events for the user
   *
   * Admin can view any volunteer's activity history for audit and compliance.
   */
  async getVolunteerActivityHistory(
    userId: string,
    params?: {
      skip?: number
      limit?: number
      filter_action?: string
      filter_date_from?: string
      filter_date_to?: string
      sort_by?: 'timestamp' | 'action'
      sort_order?: 'asc' | 'desc'
    },
  ): Promise<ActivityHistoryResponse> {
    const { data } = await api.get<ActivityHistoryResponse>(`/activity/${userId}`, { params })
    return data
  },

  /**
   * GET /activity/attendance/{attendanceId}
   * Retrieve activity history for a specific attendance record.
   *
   * @param {string} attendanceId - The attendance record ID (from check-in)
   * @returns {ActivityHistoryResponse} Array of activity events for this attendance
   *
   * Shows the complete history for one check-in session: CHECK_IN, PRESENCE_OK updates,
   * LEFT, RETURNED, early checkout requests, location updates, CHECK_OUT, etc.
   */
  async getAttendanceActivityHistory(
    attendanceId: string,
    params?: {
      skip?: number
      limit?: number
    },
  ): Promise<ActivityHistoryResponse> {
    const { data } = await api.get<ActivityHistoryResponse>(`/activity/attendance/${attendanceId}`, {
      params,
    })
    return data
  },

  /**
   * Helper: Filter activity history by action type
   * Useful for UI to show specific action types (e.g., all CHECK_INs)
   */
  filterByAction(
    history: ActivityHistoryItem[],
    action: string,
  ): ActivityHistoryItem[] {
    return history.filter((item) => item.action === action)
  },

  /**
   * Helper: Get most recent activity
   * Useful for showing "Last activity" in dashboards
   */
  getLatestActivity(history: ActivityHistoryItem[]): ActivityHistoryItem | null {
    if (history.length === 0) return null
    return history[0]
  },

  /**
   * Helper: Group activity by session
   * Useful for displaying activity grouped by event
   */
  groupBySession(
    history: ActivityHistoryItem[],
  ): Record<string, ActivityHistoryItem[]> {
    return history.reduce(
      (acc, item) => {
        const sessionId = item.session_id || 'unknown'
        if (!acc[sessionId]) acc[sessionId] = []
        acc[sessionId].push(item)
        return acc
      },
      {} as Record<string, ActivityHistoryItem[]>,
    )
  },

  /**
   * Helper: Get activity summary stats
   * Count occurrences of each activity type
   */
  getActivityStats(history: ActivityHistoryItem[]): Record<string, number> {
    return history.reduce(
      (acc, item) => {
        const activityType = item.activity_type || item.action || 'UNKNOWN'
        acc[activityType] = (acc[activityType] || 0) + 1
        return acc
      },
      {} as Record<string, number>,
    )
  },
}

