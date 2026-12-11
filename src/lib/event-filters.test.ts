import { describe, it, expect } from 'vitest'
import {
  applyEventFilters,
  DEFAULT_EVENT_FILTERS,
  filterEvents,
  getEventDateKey,
  hasActiveFilters,
  paginate,
  sortEvents,
  type EventFilterState,
} from './event-filters'
import type { EventSummary } from '@/types/event'

function makeEvent(over: Partial<EventSummary> & { id: string }): EventSummary {
  return {
    title: 'Session',
    status: 'open',
    date: '2026-08-01',
    start_time: '2026-08-01T09:00:00Z',
    end_time: '2026-08-01T17:00:00Z',
    ...over,
  }
}

const events: EventSummary[] = [
  makeEvent({ id: '1', title: 'Beach Cleanup', status: 'open', date: '2026-08-10' }),
  makeEvent({ id: '2', title: 'Food Drive', status: 'scheduled', date: '2026-08-20' }),
  makeEvent({ id: '3', title: 'Tree Planting', status: 'closed', date: '2026-07-15' }),
  makeEvent({ id: '4', title: 'beach Patrol', status: 'closed', date: '2026-09-05' }),
]

const filters = (over: Partial<EventFilterState> = {}): EventFilterState => ({
  ...DEFAULT_EVENT_FILTERS,
  ...over,
})

describe('getEventDateKey', () => {
  it('prefers date and returns the YYYY-MM-DD portion', () => {
    expect(getEventDateKey(makeEvent({ id: 'x', date: '2026-08-10' }))).toBe('2026-08-10')
  })

  it('falls back to start_time when date is absent', () => {
    const event = makeEvent({ id: 'x', start_time: '2026-05-04T08:30:00Z' })
    delete (event as Partial<EventSummary>).date
    expect(getEventDateKey(event)).toBe('2026-05-04')
  })

  it('returns an empty string when neither is present', () => {
    expect(getEventDateKey({ id: 'x', title: 't', status: 'open' } as EventSummary)).toBe('')
  })
})

describe('filterEvents', () => {
  it('returns everything by default', () => {
    expect(filterEvents(events, filters())).toHaveLength(4)
  })

  it('filters by status', () => {
    expect(filterEvents(events, filters({ status: 'closed' })).map((e) => e.id)).toEqual(['3', '4'])
  })

  it('searches the title case-insensitively', () => {
    expect(filterEvents(events, filters({ search: 'beach' })).map((e) => e.id)).toEqual(['1', '4'])
  })

  it('ignores surrounding whitespace in the search term', () => {
    expect(filterEvents(events, filters({ search: '  food  ' })).map((e) => e.id)).toEqual(['2'])
  })

  it('matches a substring anywhere in the title', () => {
    expect(filterEvents(events, filters({ search: 'plant' })).map((e) => e.id)).toEqual(['3'])
  })

  it('filters by a from-date (inclusive)', () => {
    expect(filterEvents(events, filters({ dateFrom: '2026-08-10' })).map((e) => e.id)).toEqual([
      '1',
      '2',
      '4',
    ])
  })

  it('filters by a to-date (inclusive)', () => {
    expect(filterEvents(events, filters({ dateTo: '2026-08-10' })).map((e) => e.id)).toEqual([
      '1',
      '3',
    ])
  })

  it('filters by a date range', () => {
    expect(
      filterEvents(events, filters({ dateFrom: '2026-08-01', dateTo: '2026-08-31' })).map(
        (e) => e.id,
      ),
    ).toEqual(['1', '2'])
  })

  it('combines search, status and date', () => {
    expect(
      filterEvents(events, filters({ search: 'beach', status: 'closed' })).map((e) => e.id),
    ).toEqual(['4'])
  })

  it('returns an empty list when nothing matches', () => {
    expect(filterEvents(events, filters({ search: 'nothing-here' }))).toEqual([])
  })
})

describe('sortEvents', () => {
  it('sorts by date descending by default direction', () => {
    expect(sortEvents(events, 'date', 'desc').map((e) => e.id)).toEqual(['4', '2', '1', '3'])
  })

  it('sorts by date ascending', () => {
    expect(sortEvents(events, 'date', 'asc').map((e) => e.id)).toEqual(['3', '1', '2', '4'])
  })

  it('sorts by title', () => {
    const titles = sortEvents(events, 'title', 'asc').map((e) => e.title)
    expect(titles[0].toLowerCase()).toContain('beach')
  })

  it('sorts by status in lifecycle order, not alphabetically', () => {
    // open → scheduled → closed, which is the order an operator thinks in.
    expect(sortEvents(events, 'status', 'asc').map((e) => e.status)).toEqual([
      'open',
      'scheduled',
      'closed',
      'closed',
    ])
  })

  it('does not mutate the input array', () => {
    const original = [...events]
    sortEvents(events, 'title', 'asc')
    expect(events).toEqual(original)
  })
})

describe('paginate', () => {
  const items = Array.from({ length: 25 }, (_, i) => i + 1)

  it('returns the first page', () => {
    const result = paginate(items, 1, 10)
    expect(result.items).toHaveLength(10)
    expect(result.items[0]).toBe(1)
    expect(result.totalPages).toBe(3)
    expect(result.hasPrevious).toBe(false)
    expect(result.hasNext).toBe(true)
  })

  it('returns a partial final page', () => {
    const result = paginate(items, 3, 10)
    expect(result.items).toHaveLength(5)
    expect(result.hasNext).toBe(false)
  })

  it('clamps a page beyond the end', () => {
    // Guards the case where a filter shrinks the list while the user is on a
    // later page — they must not land on a blank screen.
    const result = paginate(items, 99, 10)
    expect(result.page).toBe(3)
    expect(result.items).toHaveLength(5)
  })

  it('clamps a page below one', () => {
    expect(paginate(items, 0, 10).page).toBe(1)
  })

  it('reports one page for an empty list', () => {
    const result = paginate([], 1, 10)
    expect(result.totalPages).toBe(1)
    expect(result.items).toEqual([])
    expect(result.hasNext).toBe(false)
  })
})

describe('applyEventFilters', () => {
  it('filters, sorts and paginates together', () => {
    const result = applyEventFilters(events, filters({ sortField: 'date', sortDirection: 'asc' }), 1, 2)
    expect(result.items.map((e) => e.id)).toEqual(['3', '1'])
    expect(result.filteredCount).toBe(4)
    expect(result.totalPages).toBe(2)
  })

  it('reports the filtered count, not the raw count', () => {
    const result = applyEventFilters(events, filters({ status: 'closed' }), 1, 10)
    expect(result.filteredCount).toBe(2)
    expect(result.totalItems).toBe(2)
  })
})

describe('hasActiveFilters', () => {
  it('is false for defaults', () => {
    expect(hasActiveFilters(DEFAULT_EVENT_FILTERS)).toBe(false)
  })

  it.each([
    ['search', { search: 'x' }],
    ['status', { status: 'open' as const }],
    ['dateFrom', { dateFrom: '2026-01-01' }],
    ['dateTo', { dateTo: '2026-01-01' }],
  ])('is true when %s is set', (_label, over) => {
    expect(hasActiveFilters(filters(over))).toBe(true)
  })

  it('ignores sort settings — sorting does not hide anything', () => {
    expect(hasActiveFilters(filters({ sortField: 'title', sortDirection: 'asc' }))).toBe(false)
  })
})
