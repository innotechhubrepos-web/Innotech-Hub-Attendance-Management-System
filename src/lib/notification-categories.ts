/**
 * Notification categories.
 *
 * The contract emits many raw notification `type` strings (CHECK_IN,
 * EMERGENCY_APPROVED, EVENT_REMINDER, ACTIVITY_ASSIGNED, …). The roadmap groups
 * these into seven human categories. Mapping raw types → categories lets the
 * Notification Center filter and group by something a person recognises
 * ("Approvals", "Reminders") rather than the internal enum — and, crucially,
 * lets a single filter span every raw type that belongs to it, which a
 * server-side `type=` filter cannot express.
 *
 * Every raw type resolves to exactly one category; anything unrecognised falls
 * to `system`, so a new backend type is never dropped, only bucketed loosely.
 */

export type NotificationCategory =
  | 'attendance'
  | 'event'
  | 'activity'
  | 'approval'
  | 'reminder'
  | 'administrative'
  | 'system'

export interface NotificationCategoryMeta {
  value: NotificationCategory
  label: string
}

/** Display order for filters and grouped sections. */
export const NOTIFICATION_CATEGORIES: readonly NotificationCategoryMeta[] = [
  { value: 'attendance', label: 'Attendance' },
  { value: 'event', label: 'Events' },
  { value: 'activity', label: 'Activities' },
  { value: 'approval', label: 'Approvals' },
  { value: 'reminder', label: 'Reminders' },
  { value: 'administrative', label: 'Announcements' },
  { value: 'system', label: 'System' },
]

/**
 * Raw type → category. Deterministic: each type appears once.
 *
 * Reminders are split out from events deliberately — the roadmap treats
 * "Event notifications" (something changed about an event) and "Reminder
 * notifications" (a nudge before one) as distinct, so EVENT_REMINDER is a
 * reminder while EVENT_* lifecycle types are events.
 */
const TYPE_TO_CATEGORY: Record<string, NotificationCategory> = {
  // Attendance / presence
  CHECK_IN: 'attendance',
  CHECK_OUT: 'attendance',
  CHECK_IN_SUCCESS: 'attendance',
  CHECK_OUT_SUCCESS: 'attendance',
  LEFT_BOUNDARY: 'attendance',
  RETURNED: 'attendance',
  VOLUNTEER_LEFT: 'attendance',

  // Event lifecycle
  EVENT_CREATED: 'event',
  EVENT_UPDATED: 'event',
  EVENT_CANCELLED: 'event',
  EVENT_STARTING: 'event',

  // Reminders
  EVENT_REMINDER: 'reminder',
  REMINDER: 'reminder',

  // Activity layer
  ACTIVITY_ASSIGNED: 'activity',
  ACTIVITY_COMPLETED: 'activity',
  ACTIVITY_VERIFIED: 'activity',
  ACTIVITY_NEEDS_CHANGES: 'activity',

  // Approvals (emergency leave decisions)
  EMERGENCY: 'approval',
  EMERGENCY_APPROVED: 'approval',
  EMERGENCY_REJECTED: 'approval',

  // Administrative
  BLOCKED: 'administrative',
  GENERAL: 'administrative',
  ANNOUNCEMENT: 'administrative',

  // System / technical
  SYSTEM: 'system',
  GPS_DISCONNECTED: 'system',
}

export function getNotificationCategory(type: string): NotificationCategory {
  return TYPE_TO_CATEGORY[type] ?? 'system'
}

export function getNotificationCategoryLabel(category: NotificationCategory): string {
  return NOTIFICATION_CATEGORIES.find((c) => c.value === category)?.label ?? 'System'
}

/**
 * Types that a person needs to act on and must not silently vanish.
 *
 * A blocked volunteer, a rejected leave request, or a submission sent back for
 * changes is not "informational" — a 5-second toast that disappears is the
 * wrong medium. These are surfaced as persistent toasts (see the toaster).
 */
const CRITICAL_TYPES = new Set<string>([
  'BLOCKED',
  'EMERGENCY',
  'EMERGENCY_REJECTED',
  'ACTIVITY_NEEDS_CHANGES',
  'EVENT_CANCELLED',
])

export function isCriticalNotification(type: string): boolean {
  return CRITICAL_TYPES.has(type)
}
