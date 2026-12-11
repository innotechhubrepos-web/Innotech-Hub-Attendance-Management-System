import { describe, it, expect, beforeEach, vi, afterEach } from 'vitest'
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useActivity } from './use-activity-management'
import * as offlineDb from '@/lib/db/offline-db'
import * as connectivity from '@/lib/connectivity'
import * as activityService from '@/services/activity-management-service'

// Mock dependencies
vi.mock('@/lib/db/offline-db')
vi.mock('@/lib/connectivity')
vi.mock('@/services/activity-management-service')

describe('useActivity - Offline Caching', () => {
  let queryClient: QueryClient

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
      },
    })
    vi.clearAllMocks()
  })

  afterEach(() => {
    queryClient.clear()
  })

  const wrapper = ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  )

  const mockActivity = {
    id: 'activity-123',
    title: 'Test Activity',
    description: 'A test activity',
    event_id: 'event-1',
    status: 'published',
  }

  describe('Online fetch with caching', () => {
    it('should fetch activity from API and cache it when online', async () => {
      // Setup: online mode
      vi.mocked(connectivity.useOfflineState).mockReturnValue(false)
      vi.mocked(activityService.activityManagementService.getActivity).mockResolvedValue(
        mockActivity,
      )
      vi.mocked(offlineDb.cacheActivity).mockResolvedValue(undefined)

      const { result } = renderHook(() => useActivity('activity-123'), { wrapper })

      expect(result.current.isLoading).toBe(true)

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true)
      })

      expect(result.current.data).toEqual(mockActivity)
      expect(activityService.activityManagementService.getActivity).toHaveBeenCalledWith('activity-123')
      expect(offlineDb.cacheActivity).toHaveBeenCalledWith(mockActivity)
    })

    it('should not fail if caching throws an error', async () => {
      vi.mocked(connectivity.useOfflineState).mockReturnValue(false)
      vi.mocked(activityService.activityManagementService.getActivity).mockResolvedValue(mockActivity)
      vi.mocked(offlineDb.cacheActivity).mockRejectedValue(new Error('Cache write failed'))

      const { result } = renderHook(() => useActivity('activity-123'), { wrapper })

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true)
      })

      expect(result.current.data).toEqual(mockActivity)
    })
  })

  describe('Offline fallback', () => {
    it('should return cached activity when offline', async () => {
      vi.mocked(connectivity.useOfflineState).mockReturnValue(true)
      vi.mocked(activityService.activityManagementService.getActivity).mockRejectedValue(new Error('Network error'))
      vi.mocked(offlineDb.getCachedActivity).mockResolvedValue(mockActivity)

      const { result } = renderHook(() => useActivity('activity-123'), { wrapper })

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true)
      })

      expect(result.current.data).toEqual(mockActivity)
      expect(offlineDb.getCachedActivity).toHaveBeenCalledWith('activity-123')
    })

    it('should return error when offline and no cached activity', async () => {
      vi.mocked(connectivity.useOfflineState).mockReturnValue(true)
      vi.mocked(activityService.activityManagementService.getActivity).mockRejectedValue(new Error('Network error'))
      vi.mocked(offlineDb.getCachedActivity).mockResolvedValue(null)

      const { result } = renderHook(() => useActivity('activity-123'), { wrapper })

      await waitFor(() => {
        expect(result.current.isError).toBe(true)
      })

      expect(result.current.error?.message).toContain('Activity details unavailable')
    })
  })

  describe('Hook configuration', () => {
    it('should respect enabled option', async () => {
      vi.mocked(connectivity.useOfflineState).mockReturnValue(false)

      const { result } = renderHook(() => useActivity('activity-123', { enabled: false }), { wrapper })

      expect(result.current.isLoading).toBe(false)
      expect(activityService.activityManagementService.getActivity).not.toHaveBeenCalled()
    })

    it('should not fetch if activityId is undefined', async () => {
      vi.mocked(connectivity.useOfflineState).mockReturnValue(false)

      const { result } = renderHook(() => useActivity(undefined), { wrapper })

      expect(result.current.isLoading).toBe(false)
      expect(activityService.activityManagementService.getActivity).not.toHaveBeenCalled()
    })
  })
})
