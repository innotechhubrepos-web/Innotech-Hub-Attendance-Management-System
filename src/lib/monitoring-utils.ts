import type {
  PresenceState,
  TimelineEventType,
  PresenceHistory,
} from '@/types/monitoring'

/**
 * Get human-readable label for presence state.
 */
export function getPresenceStateLabel(state: PresenceState): string {
  const labels: Record<PresenceState, string> = {
    present: 'Present',
    temporarily_absent: 'Temporarily Absent',
    left: 'Left',
    unknown: 'Unknown',
  }
  return labels[state]
}

/**
 * Get Tailwind CSS class for presence state badge.
 */
export function getPresenceStateColor(state: PresenceState): string {
  const colors: Record<PresenceState, string> = {
    present: 'bg-green-100 text-green-800',
    temporarily_absent: 'bg-yellow-100 text-yellow-800',
    left: 'bg-red-100 text-red-800',
    unknown: 'bg-gray-100 text-gray-800',
  }
  return colors[state]
}

/**
 * Get human-readable label for timeline event type.
 */
export function getTimelineEventLabel(type: TimelineEventType): string {
  const labels: Record<TimelineEventType, string> = {
    checked_in: 'Checked In',
    left_boundary: 'Left Boundary',
    returned_boundary: 'Returned',
    check_out: 'Checked Out',
    system_message: 'System Message',
    admin_remark: 'Admin Remark',
  }
  return labels[type]
}

/**
 * Get icon type for timeline event.
 */
export function getTimelineEventIcon(type: TimelineEventType): string {
  const icons: Record<TimelineEventType, string> = {
    checked_in: '✓',
    left_boundary: '↗',
    returned_boundary: '↙',
    check_out: '✗',
    system_message: 'ⓘ',
    admin_remark: '📝',
  }
  return icons[type]
}

/**
 * Get event type color for timeline.
 */
export function getTimelineEventColor(type: TimelineEventType): string {
  const colors: Record<TimelineEventType, string> = {
    checked_in: 'text-green-600',
    left_boundary: 'text-yellow-600',
    returned_boundary: 'text-blue-600',
    check_out: 'text-red-600',
    system_message: 'text-gray-600',
    admin_remark: 'text-purple-600',
  }
  return colors[type]
}

/**
 * Format duration in seconds to readable string.
 */
export function formatPresenceDuration(seconds: number): string {
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const secs = seconds % 60

  if (hours > 0) {
    return `${hours}h ${minutes}m ${secs}s`
  } else if (minutes > 0) {
    return `${minutes}m ${secs}s`
  }
  return `${secs}s`
}

/**
 * Format timestamp to readable format.
 */
export function formatMonitoringTime(isoString: string): string {
  const date = new Date(isoString)
  return date.toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })
}

/**
 * Get warning level display for participant.
 */
export function getWarningLevelDisplay(level?: 'none' | 'away_warning' | 'extended_absence'): {
  label: string
  color: string
} {
  const displays: Record<string, { label: string; color: string }> = {
    none: { label: 'OK', color: 'text-green-600' },
    away_warning: { label: 'Away Warning', color: 'text-yellow-600' },
    extended_absence: { label: 'Extended Absence', color: 'text-red-600' },
  }
  return displays[level || 'none']
}

/**
 * Group timeline events by user for efficient rendering.
 */
export function groupTimelineEventsByUser(
  events: Array<{ user_id: string; [key: string]: unknown }>
): Map<string, Array<{ user_id: string; [key: string]: unknown }>> {
  const grouped = new Map<string, Array<{ user_id: string; [key: string]: unknown }>>()
  events.forEach((event) => {
    const userId = event.user_id
    if (!grouped.has(userId)) {
      grouped.set(userId, [])
    }
    grouped.get(userId)!.push(event)
  })
  return grouped
}

/**
 * Calculate total present time for a session.
 */
export function calculatePresentTime(history: PresenceHistory): number {
  return history.total_present_duration_seconds
}
