import { describe, it, expect } from 'vitest'
import {
  countAttendanceOutcomes,
  DEFAULT_ATTENDANCE_FILTERS,
  filterAttendanceHistory,
  filterSessionCheckIns,
  hasActiveAttendanceFilters,
  type AttendanceFilterState,
} from './attendance-filters'
import type { AttendanceHistoryItem } from '@/types/attendance'
import type { SessionCheckIn } from '@/types/event'

const filters = (over: Partial<AttendanceFilterState> = {}): AttendanceFilterState => ({
  ...DEFAULT_ATTENDANCE_FILTERS,
  ...over,
})

const history: AttendanceHistoryItem[] = [
  {
    session_id: 's1',
    session_title: 'Beach Cleanup',
    check_in_time: '2026-08-10T09:00:00Z',
    final_status: 'present',
  },
  {
    session_id: 's2',
    session_title: 'Food Drive',
    check_in_time: '2026-08-20T09:00:00Z',
    final_status: 'late',
  },
  {
    session_id: 's3',
    session_title: 'Tree Planting',
    check_in_time: '2026-07-15T09:00:00Z',
    final_status: 'rejected',
  },
]

const checkIns: SessionCheckIn[] = [
  {
    id: 'a1',
    member_id: 'm1',
    member_name: 'Alice Smith',
    check_in_time: '2026-08-01T09:00:00Z',
    distance_meters: 10,
    gps_accuracy_meters: 5,
    final_status: 'present',
  },
  {
    id: 'a2',
    member_id: 'm2',
    member_name: 'Bob Jones',
    check_in_time: '2026-08-01T10:00:00Z',
    distance_meters: 40,
    gps_accuracy_meters: 25,
    final_status: 'pending_verification',
  },
  {
    id: 'a3',
    member_id: 'm3',
    member_name: 'Carla Alvarez',
    check_in_time: '2026-08-01T08:00:00Z',
    distance_meters: 900,
    gps_accuracy_meters: 8,
    final_status: 'rejected',
  },
]

describe('filterAttendanceHistory', () => {
  it('returns everything by default, newest first', () => {
    const result = filterAttendanceHistory(history, filters())
    expect(result.map((r) => r.session_id)).toEqual(['s2', 's1', 's3'])
  })

  it('sorts oldest first when asked', () => {
    const result = filterAttendanceHistory(history, filters({ sortDirection: 'asc' }))
    expect(result.map((r) => r.session_id)).toEqual(['s3', 's1', 's2'])
  })

  it('searches the session title case-insensitively', () => {
    expect(
      filterAttendanceHistory(history, filters({ search: 'beach' })).map((r) => r.session_id),
    ).toEqual(['s1'])
  })

  it('trims the search term', () => {
    expect(
      filterAttendanceHistory(history, filters({ search: '  food  ' })).map((r) => r.session_id),
    ).toEqual(['s2'])
  })

  it('filters by outcome', () => {
    expect(
      filterAttendanceHistory(history, filters({ status: 'rejected' })).map((r) => r.session_id),
    ).toEqual(['s3'])
  })

  it('combines search and status', () => {
    expect(filterAttendanceHistory(history, filters({ search: 'tree', status: 'present' }))).toEqual(
      [],
    )
  })

  it('does not mutate the input', () => {
    const original = [...history]
    filterAttendanceHistory(history, filters({ sortDirection: 'asc' }))
    expect(history).toEqual(original)
  })
})

describe('filterSessionCheckIns', () => {
  it('searches by member name, not session title', () => {
    expect(
      filterSessionCheckIns(checkIns, filters({ search: 'carla' })).map((r) => r.id),
    ).toEqual(['a3'])
  })

  it('matches a surname substring', () => {
    expect(filterSessionCheckIns(checkIns, filters({ search: 'jones' })).map((r) => r.id)).toEqual([
      'a2',
    ])
  })

  it('filters by outcome', () => {
    expect(
      filterSessionCheckIns(checkIns, filters({ status: 'pending_verification' })).map((r) => r.id),
    ).toEqual(['a2'])
  })

  it('orders by check-in time', () => {
    expect(filterSessionCheckIns(checkIns, filters({ sortDirection: 'asc' })).map((r) => r.id)).toEqual(
      ['a3', 'a1', 'a2'],
    )
  })

  it('returns an empty list when nothing matches', () => {
    expect(filterSessionCheckIns(checkIns, filters({ search: 'nobody' }))).toEqual([])
  })
})

describe('countAttendanceOutcomes', () => {
  it('counts each outcome', () => {
    expect(countAttendanceOutcomes(checkIns)).toEqual({
      total: 3,
      present: 1,
      late: 0,
      pending_verification: 1,
      rejected: 1,
    })
  })

  it('handles an empty list', () => {
    expect(countAttendanceOutcomes([])).toEqual({
      total: 0,
      present: 0,
      late: 0,
      pending_verification: 0,
      rejected: 0,
    })
  })

  it('ignores an unknown status rather than producing NaN', () => {
    const counts = countAttendanceOutcomes([{ final_status: 'teleported' as never }])
    expect(counts.total).toBe(1)
    expect(Object.values(counts).every(Number.isFinite)).toBe(true)
  })
})

describe('hasActiveAttendanceFilters', () => {
  it('is false for defaults', () => {
    expect(hasActiveAttendanceFilters(DEFAULT_ATTENDANCE_FILTERS)).toBe(false)
  })

  it('is true when searching or filtering', () => {
    expect(hasActiveAttendanceFilters(filters({ search: 'a' }))).toBe(true)
    expect(hasActiveAttendanceFilters(filters({ status: 'late' }))).toBe(true)
  })

  it('ignores sort direction — ordering hides nothing', () => {
    expect(hasActiveAttendanceFilters(filters({ sortDirection: 'asc' }))).toBe(false)
  })
})
