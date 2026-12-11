/**
 * Offline Database Session Tests — Layer 1 Session Persistence
 *
 * Verifies that session data (EventDetail) persists in IndexedDB
 * and can be retrieved for offline Check-In rendering.
 *
 * These require IndexedDB, which jsdom does not provide; `fake-indexeddb/auto`
 * is loaded in src/setupTests.ts so they execute for real.
 */

import { describe, it, expect, afterEach } from 'vitest'
import {
  storeSession,
  getSessionById,
  clearCachedSession,
  clearAllCachedSessions,
} from './offline-db'
import type { EventDetail } from '@/types/event'

describe('Offline Database - Session Persistence (Layer 1)', () => {
  // Helper to create a test session with minimal required fields
  function createTestSession(id: string = 'session-123'): EventDetail {
    return {
      id,
      title: 'Test Session',
      status: 'open',
      date: '2025-01-15',
      start_time: '2025-01-15T09:00:00Z',
      end_time: '2025-01-15T17:00:00Z',
      purpose: 'Community cleanup',
      grace_period_minutes: 15,
      boundary_type: 'GEOJSON',
      geojson: {
        type: 'Polygon' as const,
        coordinates: [
          [
            [-73.98, 40.75],
            [-73.95, 40.75],
            [-73.95, 40.78],
            [-73.98, 40.78],
            [-73.98, 40.75],
          ],
        ],
      },
      gps_update_interval: 30,
      outside_grace_period: 300,
      auto_timeout_minutes: 480,
      attendance_records: [],
    }
  }

  // Clean up after each test
  afterEach(async () => {
    await clearAllCachedSessions()
  })

  it('Test A: Should store session to IndexedDB and retrieve it', async () => {
    const session = createTestSession('session-123')

    // Store the session
    await storeSession(session)

    // Retrieve the session
    const retrieved = await getSessionById('session-123')

    // Verify it was stored and retrieved
    expect(retrieved).not.toBeNull()
    expect(retrieved?.id).toBe('session-123')
    expect(retrieved?.title).toBe('Test Session')
    expect(retrieved?.status).toBe('open')
  })

  it('Test B: Should retrieve exact same session data including boundary', async () => {
    const session = createTestSession('session-geo')
    const boundary = {
      type: 'Polygon' as const,
      coordinates: [
        [
          [-74.0, 40.7],
          [-73.9, 40.7],
          [-73.9, 40.8],
          [-74.0, 40.8],
          [-74.0, 40.7],
        ],
      ],
    }
    session.geojson = boundary

    await storeSession(session)
    const retrieved = await getSessionById('session-geo')

    // Verify all properties match exactly
    expect(retrieved).toEqual(session)
    expect(retrieved?.geojson).toEqual(boundary)
  })

  it('Test C: Should return null for non-existent session', async () => {
    const retrieved = await getSessionById('nonexistent-session')

    expect(retrieved).toBeNull()
  })

  it('Test D: Should overwrite existing session with new data', async () => {
    const session1 = createTestSession('session-update')
    session1.title = 'Original Title'

    await storeSession(session1)

    // Overwrite with new data
    const session2 = createTestSession('session-update')
    session2.title = 'Updated Title'

    await storeSession(session2)

    // Verify the new data is stored
    const retrieved = await getSessionById('session-update')
    expect(retrieved?.title).toBe('Updated Title')
  })

  it('Test E: Should store multiple sessions independently', async () => {
    const session1 = createTestSession('session-1')
    session1.title = 'Session One'

    const session2 = createTestSession('session-2')
    session2.title = 'Session Two'

    await storeSession(session1)
    await storeSession(session2)

    // Retrieve both
    const retrieved1 = await getSessionById('session-1')
    const retrieved2 = await getSessionById('session-2')

    expect(retrieved1?.title).toBe('Session One')
    expect(retrieved2?.title).toBe('Session Two')
  })

  it('Test F: Should clear specific session only', async () => {
    const session1 = createTestSession('session-1')
    const session2 = createTestSession('session-2')

    await storeSession(session1)
    await storeSession(session2)

    // Clear only session-1
    await clearCachedSession('session-1')

    // Verify session-1 is gone but session-2 remains
    const retrieved1 = await getSessionById('session-1')
    const retrieved2 = await getSessionById('session-2')

    expect(retrieved1).toBeNull()
    expect(retrieved2).not.toBeNull()
    expect(retrieved2?.id).toBe('session-2')
  })

  it('Test G: Should clear all cached sessions', async () => {
    const session1 = createTestSession('session-1')
    const session2 = createTestSession('session-2')
    const session3 = createTestSession('session-3')

    await storeSession(session1)
    await storeSession(session2)
    await storeSession(session3)

    // Clear all
    await clearAllCachedSessions()

    // Verify all are gone
    expect(await getSessionById('session-1')).toBeNull()
    expect(await getSessionById('session-2')).toBeNull()
    expect(await getSessionById('session-3')).toBeNull()
  })

  it('Test H: Should handle sessions with complex boundary data (GeoJSON)', async () => {
    const session = createTestSession('session-complex-geo')

    // Complex polygon with multiple coordinate pairs (realistic boundary)
    const complexBoundary = {
      type: 'Polygon' as const,
      coordinates: [
        [
          [-73.99, 40.76],
          [-73.99, 40.77],
          [-73.98, 40.77],
          [-73.98, 40.765],
          [-73.975, 40.765],
          [-73.975, 40.755],
          [-73.985, 40.755],
          [-73.985, 40.76],
          [-73.99, 40.76],
        ],
      ],
    }
    session.geojson = complexBoundary

    await storeSession(session)
    const retrieved = await getSessionById('session-complex-geo')

    // Verify the complex geometry is preserved
    expect(retrieved?.geojson).toEqual(complexBoundary)
    expect(retrieved?.geojson.coordinates[0]).toHaveLength(9)
  })

  it('Test I: Should preserve attendance_records in cached session', async () => {
    const session = createTestSession('session-with-records')
    session.attendance_records = [
      {
        id: 'record-1',
        member_id: 'member-1',
        member_name: 'Alice',
        check_in_time: '2025-01-15T09:05:00Z',
        distance_meters: 12.5,
        gps_accuracy_meters: 8,
        final_status: 'present',
      },
      {
        id: 'record-2',
        member_id: 'member-2',
        member_name: 'Bob',
        check_in_time: '2025-01-15T09:15:00Z',
        distance_meters: 25.0,
        gps_accuracy_meters: 15,
        final_status: 'late',
      },
    ]

    await storeSession(session)
    const retrieved = await getSessionById('session-with-records')

    expect(retrieved?.attendance_records).toHaveLength(2)
    expect(retrieved?.attendance_records[0].member_name).toBe('Alice')
    expect(retrieved?.attendance_records[1].member_name).toBe('Bob')
  })

  it('Test J: Should handle concurrent store/retrieve operations', async () => {
    const sessions = Array.from({ length: 5 }, (_, i) =>
      createTestSession(`concurrent-${i}`),
    )

    // Store all concurrently
    await Promise.all(sessions.map((s) => storeSession(s)))

    // Retrieve all concurrently
    const retrieved = await Promise.all(
      sessions.map((s) => getSessionById(s.id)),
    )

    // Verify all were stored and retrieved
    expect(retrieved).toHaveLength(5)
    expect(retrieved.every((r) => r !== null)).toBe(true)
    expect(retrieved[0]?.id).toBe('concurrent-0')
    expect(retrieved[4]?.id).toBe('concurrent-4')
  })

  it('Test K: Should preserve all required Check-In fields', async () => {
    const session = createTestSession('session-checkin-fields')

    // Verify session has all fields required by Check-In page
    expect(session.id).toBeDefined()
    expect(session.title).toBeDefined()
    expect(session.start_time).toBeDefined()
    expect(session.end_time).toBeDefined()
    expect(session.grace_period_minutes).toBeDefined()
    expect(session.geojson).toBeDefined()
    expect(session.boundary_type).toBeDefined()
    expect(session.gps_update_interval).toBeDefined()
    expect(session.outside_grace_period).toBeDefined()

    await storeSession(session)
    const retrieved = await getSessionById('session-checkin-fields')

    // Verify all fields are present after retrieval
    expect(retrieved?.id).toBeDefined()
    expect(retrieved?.title).toBeDefined()
    expect(retrieved?.start_time).toBeDefined()
    expect(retrieved?.end_time).toBeDefined()
    expect(retrieved?.grace_period_minutes).toBeDefined()
    expect(retrieved?.geojson).toBeDefined()
    expect(retrieved?.boundary_type).toBeDefined()
    expect(retrieved?.gps_update_interval).toBeDefined()
    expect(retrieved?.outside_grace_period).toBeDefined()
  })
})
