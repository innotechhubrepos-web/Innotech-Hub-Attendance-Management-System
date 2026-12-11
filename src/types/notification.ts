/**
 * Notification types — per API_contract.md → Notifications.
 *
 * ⚠️ The contract is internally inconsistent on notification `type`: the module
 * section lists EVENT_REMINDER / CHECK_IN_SUCCESS / … while the authoritative
 * "Status Enums" section lists CHECK_IN / LEFT_BOUNDARY / RETURNED / CHECK_OUT /
 * EMERGENCY / BLOCKED / SYSTEM. We accept the union of both (plus any string)
 * and map unknown values to a sensible default, so either backend spelling works.
 */

export type NotificationStatus = 'UNREAD' | 'READ' | 'EXPIRED'

export type NotificationType =
  // Authoritative "Status Enums" list
  | 'CHECK_IN'
  | 'LEFT_BOUNDARY'
  | 'RETURNED'
  | 'CHECK_OUT'
  | 'EMERGENCY'
  | 'BLOCKED'
  | 'SYSTEM'
  // Module-section variants
  | 'EVENT_REMINDER'
  | 'CHECK_IN_SUCCESS'
  | 'CHECK_OUT_SUCCESS'
  | 'EMERGENCY_APPROVED'
  | 'EMERGENCY_REJECTED'
  | 'VOLUNTEER_LEFT'
  | 'GPS_DISCONNECTED'
  | 'GENERAL'

/** A single notification (GET /notifications item). */
export interface Notification {
  id: string
  type: NotificationType | string
  title: string
  message: string
  status: NotificationStatus
  created_at: string // ISO 8601
}

/** Optional server-side filters supported by GET /notifications. */
export interface NotificationFilters {
  status?: NotificationStatus
  type?: string
}

/** Standard success envelope used by Phase-2 module endpoints. */
export interface ApiEnvelope<T> {
  success: boolean
  message: string
  data: T
}
