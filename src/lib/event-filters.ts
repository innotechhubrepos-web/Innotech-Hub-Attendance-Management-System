/**
 * Event list filtering, sorting and pagination.
 *
 * GET /sessions returns a bare array with no server-side query support, so all
 * of this is client-side by necessity. Keeping it as pure functions (rather
 * than inline `useMemo` chains in the page) means the rules are testable and
 * the same behaviour can back both the admin list and the member view.
 *
 * If the contract later grows server-side filtering, these signatures map
 * directly onto query parameters and the page components stay unchanged.
 */

import type { EventStatus, EventSummary } from '@/types/event'

export type EventSortField = 'date' | 'title' | 'status'
export type SortDirection = 'asc' | 'desc'

export interface EventFilterState {
  /** Free-text match against the title. */
  search: string
  status: EventStatus | 'all'
  /** Inclusive lower bound, YYYY-MM-DD. Empty means unbounded. */
  dateFrom: string
  /** Inclusive upper bound, YYYY-MM-DD. Empty means unbounded. */
  dateTo: string
  sortField: EventSortField
  sortDirection: SortDirection
}

export const DEFAULT_EVENT_FILTERS: EventFilterState = {
  search: '',
  status: 'all',
  dateFrom: '',
  dateTo: '',
  sortField: 'date',
  sortDirection: 'desc',
}

export const DEFAULT_PAGE_SIZE = 9

/**
 * The list endpoint marks `date` optional, so fall back to `start_time`.
 * Returns the YYYY-MM-DD portion for date-only comparisons.
 */
export function getEventDateKey(event: EventSummary): string {
  const raw = event.date ?? event.start_time ?? ''
  // Both a plain date and a full ISO timestamp start with YYYY-MM-DD.
  return raw.slice(0, 10)
}

/** Sort rank for status so ordering is meaningful rather than alphabetical. */
const STATUS_ORDER: Record<EventStatus, number> = {
  open: 0,
  scheduled: 1,
  closed: 2,
}

export function filterEvents(
  events: readonly EventSummary[],
  filters: EventFilterState,
): EventSummary[] {
  const search = filters.search.trim().toLowerCase()

  return events.filter((event) => {
    if (filters.status !== 'all' && event.status !== filters.status) {
      return false
    }

    if (search && !event.title.toLowerCase().includes(search)) {
      return false
    }

    // Date bounds are inclusive on both ends; string comparison is safe because
    // YYYY-MM-DD sorts lexicographically the same way it sorts chronologically.
    const dateKey = getEventDateKey(event)
    if (filters.dateFrom && dateKey && dateKey < filters.dateFrom) {
      return false
    }
    if (filters.dateTo && dateKey && dateKey > filters.dateTo) {
      return false
    }

    return true
  })
}

export function sortEvents(
  events: readonly EventSummary[],
  field: EventSortField,
  direction: SortDirection,
): EventSummary[] {
  const factor = direction === 'asc' ? 1 : -1

  // Copy first: callers pass query data, and sorting in place would mutate the
  // React Query cache.
  return [...events].sort((a, b) => {
    let comparison = 0

    switch (field) {
      case 'title':
        comparison = a.title.localeCompare(b.title)
        break
      case 'status':
        comparison = STATUS_ORDER[a.status] - STATUS_ORDER[b.status]
        break
      case 'date':
      default:
        comparison = getEventDateKey(a).localeCompare(getEventDateKey(b))
        break
    }

    // Stable tiebreaker so equal keys keep a predictable order between renders.
    if (comparison === 0) {
      comparison = a.title.localeCompare(b.title)
      return comparison
    }

    return comparison * factor
  })
}

export interface PaginationResult<T> {
  items: T[]
  page: number
  pageSize: number
  totalItems: number
  totalPages: number
  hasPrevious: boolean
  hasNext: boolean
}

/**
 * Slice a list into a page.
 *
 * `page` is clamped into range, so a filter change that shrinks the result set
 * cannot strand the user on an empty page past the end.
 */
export function paginate<T>(
  items: readonly T[],
  page: number,
  pageSize: number = DEFAULT_PAGE_SIZE,
): PaginationResult<T> {
  const totalItems = items.length
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize))
  const safePage = Math.min(Math.max(1, page), totalPages)
  const start = (safePage - 1) * pageSize

  return {
    items: items.slice(start, start + pageSize),
    page: safePage,
    pageSize,
    totalItems,
    totalPages,
    hasPrevious: safePage > 1,
    hasNext: safePage < totalPages,
  }
}

/** Filter → sort → paginate, in the order a user expects. */
export function applyEventFilters(
  events: readonly EventSummary[],
  filters: EventFilterState,
  page: number,
  pageSize: number = DEFAULT_PAGE_SIZE,
): PaginationResult<EventSummary> & { filteredCount: number } {
  const filtered = filterEvents(events, filters)
  const sorted = sortEvents(filtered, filters.sortField, filters.sortDirection)
  return { ...paginate(sorted, page, pageSize), filteredCount: filtered.length }
}

/** True when anything is narrowing the list (drives the "Clear" affordance). */
export function hasActiveFilters(filters: EventFilterState): boolean {
  return (
    filters.search.trim() !== '' ||
    filters.status !== 'all' ||
    filters.dateFrom !== '' ||
    filters.dateTo !== ''
  )
}
