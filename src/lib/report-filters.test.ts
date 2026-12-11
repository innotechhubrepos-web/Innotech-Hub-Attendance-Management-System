import { describe, it, expect } from 'vitest'
import { filterEventRows, filterVolunteerRows, isVolunteerBlocked } from './report-filters'
import type { EventReportItem, VolunteerReportItem } from '@/types/reporting'

const volunteers: VolunteerReportItem[] = [
  {
    user_id: 'u1',
    name: 'Alice Smith',
    events_attended: 3,
    check_in_count: 3,
    check_out_count: 2,
    boundary_exits: 1,
    emergency_requests: 0,
    completed_activities: 4,
    block_status: 'none',
  },
  {
    user_id: 'u2',
    name: 'Bob Jones',
    events_attended: 1,
    check_in_count: 1,
    check_out_count: 1,
    boundary_exits: 0,
    emergency_requests: 1,
    completed_activities: 0,
    block_status: 'blocked',
  },
]

const events: EventReportItem[] = [
  {
    event_id: 'e1',
    event_name: 'Beach Cleanup',
    registered_volunteers: 20,
    checked_in: 18,
    checked_out: 15,
    presence_rate: 0.9,
    activities_completed: 5,
  },
  {
    event_id: 'e2',
    event_name: 'Food Drive',
    registered_volunteers: 10,
    checked_in: 8,
    checked_out: 8,
    presence_rate: 0.8,
    activities_completed: 2,
  },
]

describe('filterVolunteerRows', () => {
  it('returns all rows for an empty search', () => {
    expect(filterVolunteerRows(volunteers, '')).toHaveLength(2)
    expect(filterVolunteerRows(volunteers, '   ')).toHaveLength(2)
  })

  it('matches by name, case-insensitively', () => {
    expect(filterVolunteerRows(volunteers, 'bob').map((r) => r.user_id)).toEqual(['u2'])
    expect(filterVolunteerRows(volunteers, 'SMITH').map((r) => r.user_id)).toEqual(['u1'])
  })

  it('does not mutate the input', () => {
    const copy = [...volunteers]
    filterVolunteerRows(volunteers, 'alice')
    expect(volunteers).toEqual(copy)
  })
})

describe('filterEventRows', () => {
  it('matches by event name', () => {
    expect(filterEventRows(events, 'food').map((r) => r.event_id)).toEqual(['e2'])
  })

  it('returns nothing when unmatched', () => {
    expect(filterEventRows(events, 'zzz')).toEqual([])
  })
})

describe('isVolunteerBlocked', () => {
  it.each([
    ['none', false],
    ['', false],
    ['active', false],
    ['not_blocked', false],
    ['blocked', true],
    ['BLOCKED', true],
    ['temporary', true],
  ])('block_status "%s" → blocked=%s', (status, expected) => {
    expect(isVolunteerBlocked({ block_status: status })).toBe(expected)
  })
})
