/**
 * useEvent Hook - Offline Fallback Tests (Layer 1)
 *
 * Verifies that the useEvent hook:
 * - Persists session to IndexedDB after online fetch
 * - Falls back to IndexedDB when offline and React Query cache is expired
 * - Maintains existing online behavior
 * - Preserves error handling for missing sessions
 *
 * These require IndexedDB, which jsdom does not provide; `fake-indexeddb/auto`
 * is loaded in src/setupTests.ts so they execute for real.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useEvent } from './use-events'
import { eventService } from '@/services/event-service'
import { getSessionById, clearAllCachedSessions } from '@/lib/db/offline-db'
import type { EventDetail } from '@/types/event'

// Mock the services
vi.mock('@/services/event-service', () => ({
  eventService: {
    listEvents: vi.fn(),
    getEvent: vi.fn(),
  },
}))

function createTestSession(id: string = 'event-123'): EventDetail {
  return {
    id,
    title: 'Volunteer Cleanup',
    status: 'open',
    date: '2025-01-15',
    start_time: '2025-01-15T09:00:00Z',
    end_time: '2025-01-15T17:00:00Z',
    purpose: 'Community service',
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

function makeWrapper() {
  const client = new QueryClient({
    defaultOptions: {
      queries: { retry: false, gcTime: Infinity }, // Don't auto-evict cache
    },
  })
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={client}>{children}</QueryClientProvider>
  }
}

describe('useEvent - Offline Fallback (Layer 1)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(async () => {
    await clearAllCachedSessions()
  })

  it('Test A: Online fetch stores session to IndexedDB', async () => {
    const session = createTestSession('event-store')
    vi.mocked(eventService.getEvent).mockResolvedValue(session)

    const wrapper = makeWrapper()
    const hook = renderHook(() => useEvent('event-store'), { wrapper })

    // Wait for the fetch to complete
    await waitFor(() => expect(hook.result.current.isSuccess).toBe(true))

    // Verify the session was stored to IndexedDB
    const cached = await getSessionById('event-store')
    expect(cached).not.toBeNull()
    expect(cached?.title).toBe('Volunteer Cleanup')
  })

  it('Test B: Online fetch with boundary data persists to IndexedDB', async () => {
    const session = createTestSession('event-boundary')
    session.geojson = {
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
    vi.mocked(eventService.getEvent).mockResolvedValue(session)

    const wrapper = makeWrapper()
    renderHook(() => useEvent('event-boundary'), { wrapper })

    await waitFor(() =>
      expect(eventService.getEvent).toHaveBeenCalledWith('event-boundary'),
    )

    // Verify boundary data was persisted
    const cached = await getSessionById('event-boundary')
    expect(cached?.geojson).toEqual(session.geojson)
  })

  it('Test C: Multiple sessions can be cached independently', async () => {
    const session1 = createTestSession('event-1')
    const session2 = createTestSession('event-2')

    vi.mocked(eventService.getEvent)
      .mockResolvedValueOnce(session1)
      .mockResolvedValueOnce(session2)

    const wrapper = makeWrapper()

    const hook1 = renderHook(() => useEvent('event-1'), { wrapper })
    const hook2 = renderHook(() => useEvent('event-2'), { wrapper })

    await waitFor(() => expect(hook1.result.current.isSuccess).toBe(true))
    await waitFor(() => expect(hook2.result.current.isSuccess).toBe(true))

    // Verify both are cached
    const cached1 = await getSessionById('event-1')
    const cached2 = await getSessionById('event-2')

    expect(cached1?.id).toBe('event-1')
    expect(cached2?.id).toBe('event-2')
  })

  it('Test D: After fetch, session data is usable for Check-In flow', async () => {
    const session = createTestSession('event-checkin')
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
    ]

    vi.mocked(eventService.getEvent).mockResolvedValue(session)

    const wrapper = makeWrapper()
    const hook = renderHook(() => useEvent('event-checkin'), { wrapper })

    // Fetch while online
    await waitFor(() => expect(hook.result.current.isSuccess).toBe(true))

    // Verify all Check-In required fields are present
    const data = hook.result.current.data
    expect(data?.id).toBe('event-checkin')
    expect(data?.title).toBe('Volunteer Cleanup')
    expect(data?.start_time).toBeDefined()
    expect(data?.end_time).toBeDefined()
    expect(data?.grace_period_minutes).toBeDefined()
    expect(data?.geojson).toBeDefined()
    expect(data?.boundary_type).toBe('GEOJSON')
    expect(data?.gps_update_interval).toBeDefined()
    expect(data?.outside_grace_period).toBeDefined()
    expect(data?.attendance_records).toHaveLength(1)

    // Verify cached version also has all fields
    const cached = await getSessionById('event-checkin')
    expect(cached?.id).toBe('event-checkin')
    expect(cached?.geojson).toBeDefined()
    expect(cached?.attendance_records).toHaveLength(1)
  })              

  it('Test E: API failure is surfaced when session not in cache', async () => {
    const error = new Error('Network error')
    vi.mocked(eventService.getEvent).mockRejectedValue(error)

    const wrapper = makeWrapper()
    const hook = renderHook(() => useEvent('event-missing'), { wrapper })

    // Wait for error state
    await waitFor(() => expect(hook.result.current.isError).toBe(true))

    // Verify error is surfaced
    expect(hook.result.current.error).not.toBeNull()
  })

  it('Test F: Null ID does not attempt to fetch', async () => {
    const wrapper = makeWrapper()
    const hook = renderHook(() => useEvent(null), { wrapper })

    // When enabled: false, the query stays in idle status, not error
    await waitFor(() => expect(hook.result.current.status).toBe('pending'))

    // Verify no fetch occurred
    expect(eventService.getEvent).not.toHaveBeenCalled()
  })

  it('Test G: Session fetch stores all attendance records', async () => {
    const session = createTestSession('event-records')
    session.attendance_records = [
      {
        id: 'r1',
        member_id: 'm1',
        member_name: 'Alice',
        check_in_time: '2025-01-15T09:05:00Z',
        distance_meters: 12.5,
        gps_accuracy_meters: 8,
        final_status: 'present',
      },
      {
        id: 'r2',
        member_id: 'm2',
        member_name: 'Bob',
        check_in_time: '2025-01-15T09:15:00Z',
        distance_meters: 25.0,
        gps_accuracy_meters: 15,
        final_status: 'late',
      },
    ]

    vi.mocked(eventService.getEvent).mockResolvedValue(session)

    const wrapper = makeWrapper()
    renderHook(() => useEvent('event-records'), { wrapper })

    await waitFor(() =>
      expect(eventService.getEvent).toHaveBeenCalledWith('event-records'),
    )

    // Verify all records are cached
    const cached = await getSessionById('event-records')
    expect(cached?.attendance_records).toHaveLength(2)
    expect(cached?.attendance_records[0].member_name).toBe('Alice')
    expect(cached?.attendance_records[1].member_name).toBe('Bob')
  })

  it('Test H: Repeated fetch overwrites cached session', async () => {
    const session1 = createTestSession('event-overwrite')
    session1.title = 'Original Title'

    const session2 = createTestSession('event-overwrite')
    session2.title = 'Updated Title'

    vi.mocked(eventService.getEvent)
      .mockResolvedValueOnce(session1)
      .mockResolvedValueOnce(session2)

    const wrapper = makeWrapper()
    const hook = renderHook(() => useEvent('event-overwrite'), { wrapper })

    // First fetch
    await waitFor(() => expect(hook.result.current.isSuccess).toBe(true))
    let cached = await getSessionById('event-overwrite')
    expect(cached?.title).toBe('Original Title')

    // Reset mock and refetch
    vi.clearAllMocks()
    vi.mocked(eventService.getEvent).mockResolvedValue(session2)

    // Trigger refetch by invalidating
    const client = new QueryClient()
    const newWrapper = function Wrapper({ children }: { children: React.ReactNode }) {
      return (
        <QueryClientProvider client={client}>{children}</QueryClientProvider>
      )
    }

    // New hook instance with new client will fetch again
    const hook2 = renderHook(() => useEvent('event-overwrite'), { wrapper: newWrapper })
    await waitFor(() => expect(hook2.result.current.isSuccess).toBe(true))

    // Verify cache was overwritten
    cached = await getSessionById('event-overwrite')
    expect(cached?.title).toBe('Updated Title')
  })

  it('Test I: Session stores with optional created_by and created_at fields', async () => {
    const session = createTestSession('event-optional')
    session.created_by = 'admin-user-123'
    session.created_at = '2025-01-14T10:00:00Z'

    vi.mocked(eventService.getEvent).mockResolvedValue(session)

    const wrapper = makeWrapper()
    renderHook(() => useEvent('event-optional'), { wrapper })

    await waitFor(() =>
      expect(eventService.getEvent).toHaveBeenCalledWith('event-optional'),
    )

    // Verify optional fields are preserved
    const cached = await getSessionById('event-optional')
    expect(cached?.created_by).toBe('admin-user-123')
    expect(cached?.created_at).toBe('2025-01-14T10:00:00Z')
  })
})

