/**
 * Member Activities Offline Fallback Tests — Layer 1
 * 
 * Verifies that MemberActivitiesPage can load cached activity data when offline.
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useMemberActivities } from '@/hooks/use-member-activities'
import { activityManagementService } from '@/services/activity-management-service'
import { 
  clearCachedMemberActivities,
  getCachedMemberActivities,
} from '@/lib/db/offline-db'
import type { MemberAssignmentListItem } from '@/types/activity'

vi.mock('@/services/activity-management-service')
vi.mock('@/lib/connectivity', () => ({
  useOfflineState: vi.fn(() => false),
}))

const createTestActivity = (overrides?: Partial<MemberAssignmentListItem>): MemberAssignmentListItem => ({
  assignment_id: 'assign-' + Math.random().toString(36).slice(2),
  activity_id: 'act-' + Math.random().toString(36).slice(2),
  title: 'Test Activity',
  priority: 'HIGH',
  status: 'ASSIGNED' as const,
  due_time: '2026-09-15T14:00:00Z',
  ...overrides,
})

function makeWrapper(queryClient?: QueryClient) {
  const client = queryClient ?? new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  })
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  )
}

describe('useMemberActivities — Offline Fallback (Layer 1)', () => {
  beforeEach(async () => {
    vi.clearAllMocks()
    await clearCachedMemberActivities()
    
    // Set up default mocks
    const { useOfflineState } = await import('@/lib/connectivity')
    vi.mocked(useOfflineState).mockReturnValue(false) // Default to online
  })

  afterEach(async () => {
    await clearCachedMemberActivities()
  })

  it('should fetch and cache member activities online', async () => {
    const testActivities = [
      createTestActivity({ title: 'Activity 1' }),
      createTestActivity({ title: 'Activity 2' }),
    ]

    vi.mocked(activityManagementService.getMemberAssignments).mockResolvedValue(testActivities)

    const wrapper = makeWrapper()
    const hook = renderHook(() => useMemberActivities(), { wrapper })

    await waitFor(() => expect(hook.result.current.isSuccess).toBe(true))

    expect(hook.result.current.data).toEqual(testActivities)

    // Verify cache was populated
    const cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(2)
    expect(cached[0].title).toBe('Activity 1')
  })

  it('should replace cached activities on refresh', async () => {
    const activity1 = createTestActivity({ title: 'Activity 1' })
    const activity2 = createTestActivity({ title: 'Activity 2' })
    const activity3 = createTestActivity({ title: 'Activity 3' })

    // First fetch
    vi.mocked(activityManagementService.getMemberAssignments).mockResolvedValue([activity1, activity2])
    
    const wrapper = makeWrapper()
    const hook = renderHook(() => useMemberActivities(), { wrapper })

    await waitFor(() => expect(hook.result.current.isSuccess).toBe(true))
    let cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(2)

    // Simulate refresh with new data
    vi.mocked(activityManagementService.getMemberAssignments).mockResolvedValue([activity3])
    
    // Force refetch and await the result
    await hook.result.current.refetch()
    
    // Verify cache was updated
    cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(1)
    expect(cached[0].title).toBe('Activity 3')
  })

  it('should use cache when offline after successful online fetch', async () => {
    const testActivities = [
      createTestActivity({ title: 'Offline Activity' }),
    ]

    // First: online fetch succeeds
    vi.mocked(activityManagementService.getMemberAssignments).mockResolvedValue(testActivities)

    const onlineClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
      },
    })
    const onlineWrapper = makeWrapper(onlineClient)
    const onlineHook = renderHook(() => useMemberActivities(), { wrapper: onlineWrapper })

    await waitFor(() => expect(onlineHook.result.current.isSuccess).toBe(true))
    
    // Verify cache populated
    const cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(1)

    // Now go offline: mock API to fail
    vi.mocked(activityManagementService.getMemberAssignments).mockRejectedValue(
      new Error('Network error')
    )

    // Re-mock useOfflineState to return true
    const { useOfflineState } = await import('@/lib/connectivity')
    vi.mocked(useOfflineState).mockReturnValue(true)

    const offlineClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
      },
    })
    const offlineWrapper = makeWrapper(offlineClient)
    const offlineHook = renderHook(() => useMemberActivities(), { wrapper: offlineWrapper })

    await waitFor(() => expect(offlineHook.result.current.isSuccess).toBe(true))

    // Should return cached data even though API failed
    expect(offlineHook.result.current.data).toEqual(testActivities)
  })

  it('should handle error when offline and no cache available', async () => {
    // Make sure cache is empty
    const cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(0)

    // Mock API to fail
    vi.mocked(activityManagementService.getMemberAssignments).mockRejectedValue(
      new Error('Network error')
    )

    // Create hook with longer timeout for error state
    const wrapper = makeWrapper()
    const hook = renderHook(() => useMemberActivities(), { wrapper })

    // Wait for the query to finish (either success or error)
    // The hook should end in error state since the API fails and no cache exists
    await waitFor(() => {
      expect(hook.result.current.isPending).toBe(false)
    }, { timeout: 10000 })
    
    // Now check that it's in error state
    expect(hook.result.current.isError).toBe(true)
    expect(hook.result.current.error).toBeDefined()
  })
})
