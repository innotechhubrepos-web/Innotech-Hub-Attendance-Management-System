import { describe, it, expect, vi } from 'vitest'
import {
  buildEventTimeline,
  describeBoundary,
  extractCorners,
  summariseAttendance,
} from './event-detail-utils'
import type { EventDetail, SessionCheckIn } from '@/types/event'

vi.mock('@/lib/logger', () => ({
  logger: { warn: vi.fn(), error: vi.fn(), info: vi.fn(), debug: vi.fn() },
}))

function makeCheckIn(over: Partial<SessionCheckIn> & { id: string }): SessionCheckIn {
  return {
    member_id: 'm1',
    member_name: 'Alex Doe',
    check_in_time: '2026-08-01T09:15:00Z',
    distance_meters: 12.4,
    gps_accuracy_meters: 5,
    final_status: 'present',
    ...over,
  }
}

function makeEvent(over: Partial<EventDetail> = {}): EventDetail {
  return {
    id: 'e1',
    title: 'Beach Cleanup',
    status: 'open',
    date: '2026-08-01',
    start_time: '2026-08-01T09:00:00Z',
    end_time: '2026-08-01T17:00:00Z',
    grace_period_minutes: 10,
    boundary_type: 'GEOJSON',
    boundary: {},
    gps_update_interval: 60,
    outside_grace_period: 300,
    auto_timeout_minutes: 30,
    attendance_records: [],
    ...over,
  }
}

describe('extractCorners', () => {
  it('reads a GeoJSON Polygon', () => {
    const corners = extractCorners({
      type: 'Polygon',
      coordinates: [
        [
          [77.5, 12.9],
          [77.6, 12.9],
          [77.6, 13.0],
          [77.5, 12.9],
        ],
      ],
    })
    expect(corners.length).toBeGreaterThanOrEqual(3)
    expect(corners[0]).toMatchObject({ lat: 12.9, lng: 77.5 })
  })

  it('reads a bare [lng, lat] array', () => {
    const corners = extractCorners([
      [77.5, 12.9],
      [77.6, 12.9],
      [77.6, 13.0],
    ] as never)
    expect(corners).toEqual([
      { lat: 12.9, lng: 77.5 },
      { lat: 12.9, lng: 77.6 },
      { lat: 13.0, lng: 77.6 },
    ])
  })

  it('reads a { points: [...] } wrapper with lat/lng objects', () => {
    const corners = extractCorners({
      points: [
        { lat: 1, lng: 2 },
        { latitude: 3, longitude: 4 },
      ],
    })
    expect(corners).toEqual([
      { lat: 1, lng: 2 },
      { lat: 3, lng: 4 },
    ])
  })

  it('drops unparseable points instead of producing NaN corners', () => {
    const corners = extractCorners({ points: [{ lat: 1, lng: 2 }, { nope: true }] } as never)
    expect(corners).toEqual([{ lat: 1, lng: 2 }])
  })

  it('returns an empty list for undefined or unrecognised input', () => {
    expect(extractCorners(undefined)).toEqual([])
    expect(extractCorners({})).toEqual([])
    expect(extractCorners({ type: 'Point' } as never)).toEqual([])
  })
})

describe('describeBoundary', () => {
  it('reports corner count and area for a drawable polygon', () => {
    const result = describeBoundary({
      points: [
        { lat: 12.9, lng: 77.5 },
        { lat: 12.9, lng: 77.51 },
        { lat: 12.91, lng: 77.51 },
        { lat: 12.91, lng: 77.5 },
      ],
    })
    expect(result.cornerCount).toBe(4)
    expect(result.canRender).toBe(true)
    expect(result.areaSquareMeters).toBeGreaterThan(0)
  })

  it('is not drawable with fewer than three corners', () => {
    const result = describeBoundary({ points: [{ lat: 1, lng: 2 }, { lat: 3, lng: 4 }] })
    expect(result.cornerCount).toBe(2)
    expect(result.canRender).toBe(false)
    expect(result.areaSquareMeters).toBe(0)
  })
})

describe('summariseAttendance', () => {
  it('counts each outcome', () => {
    const event = makeEvent({
      attendance_records: [
        makeCheckIn({ id: '1', final_status: 'present' }),
        makeCheckIn({ id: '2', final_status: 'present' }),
        makeCheckIn({ id: '3', final_status: 'late' }),
        makeCheckIn({ id: '4', final_status: 'rejected' }),
        makeCheckIn({ id: '5', final_status: 'pending_verification' }),
      ],
    })
    expect(summariseAttendance(event)).toEqual({
      total: 5,
      present: 2,
      late: 1,
      pending_verification: 1,
      rejected: 1,
    })
  })

  it('handles a session with no check-ins', () => {
    expect(summariseAttendance(makeEvent())).toEqual({
      total: 0,
      present: 0,
      late: 0,
      pending_verification: 0,
      rejected: 0,
    })
  })

  it('ignores an unknown status rather than creating a NaN bucket', () => {
    const event = makeEvent({
      attendance_records: [makeCheckIn({ id: '1', final_status: 'teleported' as never })],
    })
    const counts = summariseAttendance(event)
    expect(counts.total).toBe(1)
    expect(Object.values(counts).every((v) => Number.isFinite(v))).toBe(true)
  })
})

describe('buildEventTimeline', () => {
  it('orders entries chronologically', () => {
    const event = makeEvent({
      created_at: '2026-07-20T10:00:00Z',
      attendance_records: [
        makeCheckIn({ id: '1', check_in_time: '2026-08-01T09:15:00Z' }),
        makeCheckIn({ id: '2', check_in_time: '2026-08-01T09:05:00Z', member_name: 'Bo' }),
      ],
    })

    const timeline = buildEventTimeline(event)
    const times = timeline.map((entry) => new Date(entry.at).getTime())
    expect([...times]).toEqual([...times].sort((a, b) => a - b))
  })

  it('includes creation, schedule and each check-in', () => {
    const event = makeEvent({
      created_at: '2026-07-20T10:00:00Z',
      attendance_records: [makeCheckIn({ id: '1' })],
    })

    const kinds = buildEventTimeline(event).map((entry) => entry.kind)
    expect(kinds).toContain('created')
    expect(kinds).toContain('start')
    expect(kinds).toContain('end')
    expect(kinds).toContain('check-in')
  })

  it('omits the creation entry when the backend did not send created_at', () => {
    // The detail response may omit audit fields; inventing one would assert
    // something the backend never told us.
    const timeline = buildEventTimeline(makeEvent())
    expect(timeline.some((entry) => entry.kind === 'created')).toBe(false)
  })

  it('labels the schedule as scheduled, not as having happened', () => {
    const timeline = buildEventTimeline(makeEvent())
    expect(timeline.find((e) => e.kind === 'end')?.title).toMatch(/scheduled/i)
  })

  it('tones a rejected check-in down rather than marking it a success', () => {
    const event = makeEvent({
      attendance_records: [makeCheckIn({ id: '1', final_status: 'rejected' })],
    })
    const entry = buildEventTimeline(event).find((e) => e.kind === 'check-in')
    expect(entry?.tone).toBe('muted')
  })

  it('describes distance and outcome for a check-in', () => {
    const event = makeEvent({
      attendance_records: [
        makeCheckIn({ id: '1', distance_meters: 12.6, final_status: 'pending_verification' }),
      ],
    })
    const entry = buildEventTimeline(event).find((e) => e.kind === 'check-in')
    expect(entry?.detail).toContain('13 m')
    expect(entry?.detail).toContain('pending verification')
  })
})
