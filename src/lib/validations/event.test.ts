import { describe, it, expect } from 'vitest'
import { createEventSchema } from './event'

const validGeoJson = JSON.stringify({
  type: 'Polygon',
  coordinates: [
    [
      [77.5944, 12.9715],
      [77.5951, 12.9715],
      [77.5951, 12.9722],
      [77.5944, 12.9715],
    ],
  ],
})

const validEvent = {
  title: 'Workshop Attendance',
  purpose: 'Weekly workshop',
  date: '2026-08-01',
  start_time: '2026-08-01T09:00:00Z',
  end_time: '2026-08-01T12:00:00Z',
  grace_period_minutes: 10,
  boundary_type: 'GEOJSON' as const,
  boundary: validGeoJson,
  gps_update_interval: 15,
  outside_grace_period: 10,
  auto_timeout_minutes: 30,
}

describe('createEventSchema', () => {
  it('validates a complete contract-shaped event', () => {
    expect(createEventSchema.safeParse(validEvent).success).toBe(true)
  })

  it('requires a title', () => {
    expect(createEventSchema.safeParse({ ...validEvent, title: '' }).success).toBe(false)
  })

  it('rejects an invalid date format', () => {
    expect(createEventSchema.safeParse({ ...validEvent, date: '08/01/2026' }).success).toBe(false)
  })

  it('rejects end_time before start_time', () => {
    const result = createEventSchema.safeParse({
      ...validEvent,
      start_time: '2026-08-01T12:00:00Z',
      end_time: '2026-08-01T09:00:00Z',
    })
    expect(result.success).toBe(false)
  })

  it('rejects a non-positive gps_update_interval', () => {
    expect(createEventSchema.safeParse({ ...validEvent, gps_update_interval: 0 }).success).toBe(false)
  })

  it('allows outside_grace_period of zero', () => {
    expect(createEventSchema.safeParse({ ...validEvent, outside_grace_period: 0 }).success).toBe(true)
  })

  it('rejects a non-Polygon GeoJSON boundary', () => {
    expect(
      createEventSchema.safeParse({ ...validEvent, boundary: '{"type":"Point","coordinates":[0,0]}' }).success,
    ).toBe(false)
  })

  it('rejects a malformed JSON boundary', () => {
    expect(createEventSchema.safeParse({ ...validEvent, boundary: 'not json' }).success).toBe(false)
  })

  it('requires at least three captured points', () => {
    const tooFew = createEventSchema.safeParse({
      ...validEvent,
      boundary_type: 'CAPTURED_POINTS',
      boundary: JSON.stringify([
        [1, 2],
        [3, 4],
      ]),
    })
    expect(tooFew.success).toBe(false)

    const enough = createEventSchema.safeParse({
      ...validEvent,
      boundary_type: 'CAPTURED_POINTS',
      boundary: JSON.stringify([
        [1, 2],
        [3, 4],
        [5, 6],
      ]),
    })
    expect(enough.success).toBe(true)
  })
})
