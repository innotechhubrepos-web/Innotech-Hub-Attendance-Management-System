/**
 * Filtering, searching and sorting for attendance records.
 *
 * Two different record shapes need the same treatment:
 *   • the member's own history (`AttendanceHistoryItem` — searched by session)
 *   • a session's check-ins for admins (`SessionCheckIn` — searched by member)
 *
 * Neither endpoint supports query parameters, so this runs client-side. Kept as
 * pure functions so the rules are unit-tested once and reused by both screens.
 */

import type { AttendanceHistoryItem, AttendanceStatus } from '@/types/attendance'
import type { SessionCheckIn } from '@/types/event'

export type AttendanceSortDirection = 'asc' | 'desc'

export interface AttendanceFilterState {
  /** Free-text match — session title for members, member name for admins. */
  search: string
  status: AttendanceStatus | 'all'
  /** Ordering by check-in time. */
  sortDirection: AttendanceSortDirection
}

export const DEFAULT_ATTENDANCE_FILTERS: AttendanceFilterState = {
  search: '',
  status: 'all',
  sortDirection: 'desc',
}

export const ATTENDANCE_PAGE_SIZE = 10

/** Every status the contract defines, in the order they are shown. */
export const ATTENDANCE_STATUSES: readonly AttendanceStatus[] = [
  'present',
  'late',
  'pending_verification',
  'rejected',
]

export function hasActiveAttendanceFilters(filters: AttendanceFilterState): boolean {
  return filters.search.trim() !== '' || filters.status !== 'all'
}

/** Shape-agnostic core: match on a caller-supplied searchable string. */
function matches(
  searchable: string,
  status: AttendanceStatus,
  filters: AttendanceFilterState,
): boolean {
  if (filters.status !== 'all' && status !== filters.status) return false

  const term = filters.search.trim().toLowerCase()
  if (term && !searchable.toLowerCase().includes(term)) return false

  return true
}

function byCheckInTime<T extends { check_in_time: string }>(
  items: readonly T[],
  direction: AttendanceSortDirection,
): T[] {
  const factor = direction === 'asc' ? 1 : -1
  // Copy first — sorting query data in place would mutate the React Query cache.
  return [...items].sort(
    (a, b) =>
      (new Date(a.check_in_time).getTime() - new Date(b.check_in_time).getTime()) * factor,
  )
}

/** The member's own history: searched by session title. */
export function filterAttendanceHistory(
  items: readonly AttendanceHistoryItem[],
  filters: AttendanceFilterState,
): AttendanceHistoryItem[] {
  const filtered = items.filter((item) =>
    matches(item.session_title ?? '', item.final_status, filters),
  )
  return byCheckInTime(filtered, filters.sortDirection)
}

/** A session's check-ins for admins: searched by member name. */
export function filterSessionCheckIns(
  records: readonly SessionCheckIn[],
  filters: AttendanceFilterState,
): SessionCheckIn[] {
  const filtered = records.filter((record) =>
    matches(record.member_name ?? '', record.final_status, filters),
  )
  return byCheckInTime(filtered, filters.sortDirection)
}

export interface AttendanceCounts {
  total: number
  present: number
  late: number
  pending_verification: number
  rejected: number
}

/**
 * Count outcomes across any record set carrying `final_status`.
 * Guards against an unrecognised status so a backend addition cannot produce
 * a NaN tile.
 */
export function countAttendanceOutcomes(
  records: readonly { final_status: AttendanceStatus }[],
): AttendanceCounts {
  const counts: AttendanceCounts = {
    total: records.length,
    present: 0,
    late: 0,
    pending_verification: 0,
    rejected: 0,
  }
  for (const record of records) {
    if (ATTENDANCE_STATUSES.includes(record.final_status)) {
      counts[record.final_status] += 1
    }
  }
  return counts
}
