import { describe, it, expect, beforeEach, vi, afterEach } from 'vitest'
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/query-client'
import { usePresenceMonitoring, useParticipantPresenceHistory } from './use-monitoring'
import { monitoringService } from '@/services/monitoring-service'
import type { ContractPresenceEvent } from '@/lib/presence-aggregation'

vi.mock('@/services/monitoring-service', () => ({
  monitoringService: {
    listPresenceEvents: vi.fn(),
    getParticipantPresenceHistory: vi.fn(),
    submitLocationUpdate: vi.fn(),
  },
}))

const wrapper = ({ children }: { children: React.ReactNode }) => (
  <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
)

/** Deterministic clock so staleness warnings do not depend on the wall clock. */
const NOW = new Date('2026-08-02T12:00:00Z')

const presenceEvents: ContractPresenceEvent[] = [
  {
    attendance_id: 'att-1',
    status: 'PRESENCE_OK',
    captured_at: '2026-08-02T11:59:00Z',
    inside_boundary: true,
    user_name: 'John Doe',
  },
  {
    attendance_id: 'att-2',
    status: 'LEFT',
    captured_at: '2026-08-02T11:58:00Z',
    inside_boundary: false,
    user_name: 'Jane Roe',
  },
  {
    attendance_id: 'att-3',
    status: 'CHECK_OUT',
    captured_at: '2026-08-02T11:00:00Z',
    user_name: 'Sam Poe',
  },
]

describe('usePresenceMonitoring', () => {
  beforeEach(() => vi.clearAllMocks())
  afterEach(() => queryClient.clear())

  it('does not fetch without an event id', () => {
    const { result } = renderHook(() => usePresenceMonitoring(null), { wrapper })

    expect(monitoringService.listPresenceEvents).not.toHaveBeenCalled()
    expect(result.current.monitoring).toBeNull()
    expect(result.current.summary).toBeNull()
  })

  it('derives monitoring, summary and timeline from ONE request', async () => {
    // The regression this hook exists for: three separate hooks previously
    // each fetched the same payload to build these three views.
    vi.mocked(monitoringService.listPresenceEvents).mockResolvedValue(presenceEvents)

    const { result } = renderHook(() => usePresenceMonitoring('evt1', { autoRefresh: false, now: NOW }), {
      wrapper,
    })

    await waitFor(() => expect(result.current.hasData).toBe(true))

    expect(monitoringService.listPresenceEvents).toHaveBeenCalledTimes(1)
    expect(result.current.monitoring?.total_participants).toBe(3)
    expect(result.current.summary?.present).toHaveLength(1)
    expect(result.current.summary?.temporarily_absent).toHaveLength(1)
    expect(result.current.summary?.completed).toHaveLength(1)
    expect(result.current.timeline).toHaveLength(3)
  })

  it('uses the supplied session name and window', async () => {
    vi.mocked(monitoringService.listPresenceEvents).mockResolvedValue(presenceEvents)

    const { result } = renderHook(
      () =>
        usePresenceMonitoring('evt1', {
          autoRefresh: false,
          now: NOW,
          eventName: 'Beach Cleanup',
          startTime: '2026-08-02T08:00:00Z',
          endTime: '2026-08-02T16:00:00Z',
        }),
      { wrapper },
    )

    await waitFor(() => expect(result.current.hasData).toBe(true))
    expect(result.current.monitoring?.event_name).toBe('Beach Cleanup')
    expect(result.current.monitoring?.expected_duration_seconds).toBe(8 * 3600)
  })

  it('surfaces derived alerts and health rather than hardcoded values', async () => {
    vi.mocked(monitoringService.listPresenceEvents).mockResolvedValue(presenceEvents)

    const { result } = renderHook(() => usePresenceMonitoring('evt1', { autoRefresh: false, now: NOW }), {
      wrapper,
    })

    await waitFor(() => expect(result.current.hasData).toBe(true))
    // One participant is outside the boundary, so this must not read healthy.
    expect(result.current.alerts.length).toBeGreaterThan(0)
    expect(result.current.health).toBe('warning')
  })

  it('reports healthy with no alerts when everyone is present', async () => {
    vi.mocked(monitoringService.listPresenceEvents).mockResolvedValue([presenceEvents[0]])

    const { result } = renderHook(() => usePresenceMonitoring('evt1', { autoRefresh: false, now: NOW }), {
      wrapper,
    })

    await waitFor(() => expect(result.current.hasData).toBe(true))
    expect(result.current.alerts).toEqual([])
    expect(result.current.health).toBe('healthy')
  })

  it('exposes an error state when the request fails', async () => {
    vi.mocked(monitoringService.listPresenceEvents).mockRejectedValue(
      Object.assign(new Error('boom'), { code: 'HTTP_ERROR', status: 500, message: 'boom' }),
    )

    const { result } = renderHook(() => usePresenceMonitoring('evt1', { autoRefresh: false, now: NOW }), {
      wrapper,
    })

    await waitFor(() => expect(result.current.isError).toBe(true), { timeout: 5000 })
    expect(result.current.hasData).toBe(false)
  })

  it('exposes a refresh function', async () => {
    vi.mocked(monitoringService.listPresenceEvents).mockResolvedValue(presenceEvents)

    const { result } = renderHook(() => usePresenceMonitoring('evt1', { autoRefresh: false, now: NOW }), {
      wrapper,
    })

    await waitFor(() => expect(result.current.hasData).toBe(true))
    expect(typeof result.current.refresh).toBe('function')

    result.current.refresh()
    await waitFor(() => expect(monitoringService.listPresenceEvents).toHaveBeenCalledTimes(2))
  })
})

describe('useParticipantPresenceHistory', () => {
  beforeEach(() => vi.clearAllMocks())
  afterEach(() => queryClient.clear())

  const mockPresenceHistory = {
    participant: {
      user_id: 'att-1',
      user_name: 'John Doe',
      status: 'present' as const,
      check_in_time: '2026-08-02T10:00:00Z',
      is_verified: true,
      warning_level: 'none' as const,
    },
    timeline: [],
    current_state: 'present' as const,
    total_present_duration_seconds: 1800,
    last_update_time: '2026-08-02T10:30:00Z',
  }

  it('does not fetch without an attendance id', () => {
    const { result } = renderHook(() => useParticipantPresenceHistory(null), { wrapper })
    expect(result.current.data).toBeUndefined()
    expect(monitoringService.getParticipantPresenceHistory).not.toHaveBeenCalled()
  })

  it('fetches presence history for an attendance record', async () => {
    vi.mocked(monitoringService.getParticipantPresenceHistory).mockResolvedValue(
      mockPresenceHistory,
    )

    const { result } = renderHook(() => useParticipantPresenceHistory('att-1'), { wrapper })

    await waitFor(() => expect(result.current.data).toBeDefined())
    expect(result.current.data).toEqual(mockPresenceHistory)
  })
})
