import type { EventStatus } from '@/types/event'

/**
 * Format ISO datetime string to readable format.
 */
export function formatEventDateTime(isoString: string): string {
  const date = new Date(isoString)
  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

/**
 * Format ISO datetime string to date only.
 */
export function formatEventDate(isoString: string): string {
  const date = new Date(isoString)
  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

/**
 * Format ISO datetime string to time only.
 */
export function formatEventTime(isoString: string): string {
  const date = new Date(isoString)
  return date.toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
  })
}

/**
 * Get human-readable label for session status (scheduled → open → closed).
 */
export function getEventStatusLabel(status: EventStatus): string {
  const labels: Record<EventStatus, string> = {
    scheduled: 'Scheduled',
    open: 'Open',
    closed: 'Closed',
  }
  return labels[status]
}

/**
 * Get Tailwind CSS class for session status badge.
 */
export function getEventStatusColor(status: EventStatus): string {
  const colors: Record<EventStatus, string> = {
    scheduled: 'bg-amber-100 text-amber-800',
    open: 'bg-green-100 text-green-800',
    closed: 'bg-slate-100 text-slate-800',
  }
  return colors[status]
}

/**
 * Check if an event is ongoing (started and not yet ended) by wall-clock time.
 */
export function isEventActive(startTime: string, endTime: string): boolean {
  const now = new Date()
  const start = new Date(startTime)
  const end = new Date(endTime)
  return now >= start && now <= end
}

/**
 * Check if an event has started.
 */
export function hasEventStarted(startTime: string): boolean {
  return new Date() >= new Date(startTime)
}

/**
 * Check if an event has ended.
 */
export function hasEventEnded(endTime: string): boolean {
  return new Date() >= new Date(endTime)
}

/**
 * Get time remaining until event ends, in readable format.
 */
export function getTimeUntilEventEnd(endTime: string): string {
  const now = new Date()
  const end = new Date(endTime)
  const diff = end.getTime() - now.getTime()

  if (diff <= 0) return 'Ended'

  const hours = Math.floor(diff / (1000 * 60 * 60))
  const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60))

  if (hours > 0) {
    return `${hours}h ${minutes}m remaining`
  }
  return `${minutes}m remaining`
}
