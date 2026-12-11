/**
 * Event-management workflow: list → close → the list refetches.
 *
 * An integration test at the hook level — the query and the mutation are real,
 * only the service is mocked. It proves the pieces are wired together: closing a
 * session invalidates the cached list so stale data cannot linger on screen.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderHook, waitFor, act } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useEvents } from './use-events'
import { useCloseEvent } from './use-event-mutation'
import { eventService } from '@/services/event-service'
import type { EventSummary } from '@/types/event'

vi.mock('@/services/event-service', () => ({
  eventService: {
    listEvents: vi.fn(),
    closeEvent: vi.fn(),
  },
}))

const openEvent: EventSummary = {
  id: 's1',
  title: 'Cleanup',
  status: 'open',
  start_time: '2026-08-01T09:00:00Z',
  end_time: '2026-08-01T17:00:00Z',
}

function makeWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={client}>{children}</QueryClientProvider>
  }
}

describe('event management workflow', () => {
  beforeEach(() => vi.clearAllMocks())

  it('refetches the session list after a close succeeds', async () => {
    // First list: one OPEN session. After close: same session, now CLOSED.
    vi.mocked(eventService.listEvents)
      .mockResolvedValueOnce([openEvent])
      .mockResolvedValueOnce([{ ...openEvent, status: 'closed' }])
    vi.mocked(eventService.closeEvent).mockResolvedValue({ id: 's1', status: 'closed' })

    const wrapper = makeWrapper()
    const list = renderHook(() => useEvents(), { wrapper })
    const close = renderHook(() => useCloseEvent(), { wrapper })

    await waitFor(() => expect(list.result.current.data).toHaveLength(1))
    expect(list.result.current.data?.[0].status).toBe('open')

    await act(async () => {
      await close.result.current.mutateAsync('s1')
    })

    expect(eventService.closeEvent).toHaveBeenCalledWith('s1')

    // The invalidation triggered a second list fetch; the status flips.
    await waitFor(() => expect(eventService.listEvents).toHaveBeenCalledTimes(2))
    await waitFor(() => expect(list.result.current.data?.[0].status).toBe('closed'))
  })

  it('surfaces a close failure without refetching the list', async () => {
    vi.mocked(eventService.listEvents).mockResolvedValue([openEvent])
    vi.mocked(eventService.closeEvent).mockRejectedValue({
      code: 'HTTP_ERROR',
      message: 'Cannot close',
      status: 409,
    })

    const wrapper = makeWrapper()
    const list = renderHook(() => useEvents(), { wrapper })
    const close = renderHook(() => useCloseEvent(), { wrapper })

    await waitFor(() => expect(list.result.current.data).toHaveLength(1))

    await act(async () => {
      await close.result.current.mutateAsync('s1').catch(() => {})
    })

    await waitFor(() => expect(close.result.current.isError).toBe(true))
    // A failed close must not invalidate/refetch — the list stays as it was.
    expect(eventService.listEvents).toHaveBeenCalledTimes(1)
  })
})
