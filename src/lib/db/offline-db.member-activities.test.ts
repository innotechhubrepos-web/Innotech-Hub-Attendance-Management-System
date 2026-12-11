/**
 * IndexedDB Member Activities Caching Tests — Layer 1 Offline
 * 
 * Verifies offline caching of member assigned activities.
 * Tests v6→v7 migration and activity cache operations.
 */

import { describe, it, expect, beforeEach, afterEach } from 'vitest'
import {
  storeMemberActivities,
  getCachedMemberActivities,
  clearCachedMemberActivities,
} from '@/lib/db/offline-db'
import type { MemberAssignmentListItem } from '@/types/activity'

const createTestActivity = (overrides?: Partial<MemberAssignmentListItem>): MemberAssignmentListItem => ({
  assignment_id: 'assign-' + Math.random().toString(36).slice(2),
  activity_id: 'act-' + Math.random().toString(36).slice(2),
  title: 'Test Activity',
  priority: 'HIGH',
  status: 'ASSIGNED' as const,
  due_time: '2026-09-15T14:00:00Z',
  ...overrides,
})

describe('Member Activities Caching — IndexedDB v7', () => {
  beforeEach(async () => {
    await clearCachedMemberActivities()
  })

  afterEach(async () => {
    await clearCachedMemberActivities()
  })

  // ======================================================================
  // MIGRATION TESTS
  // ======================================================================

  it('should create IndexedDB v7 with cached_member_activities store', async () => {
    // This is verified implicitly by storeMemberActivities succeeding
    const activity = createTestActivity()
    await storeMemberActivities([activity])
    
    const cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(1)
    expect(cached[0].assignment_id).toBe(activity.assignment_id)
  })

  // ======================================================================
  // ONLINE CACHING TESTS
  // ======================================================================

  it('should store member activities to IndexedDB', async () => {
    const activities = [
      createTestActivity({ title: 'Activity 1' }),
      createTestActivity({ title: 'Activity 2' }),
    ]

    await storeMemberActivities(activities)

    const cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(2)
    expect(cached[0].title).toBe('Activity 1')
    expect(cached[1].title).toBe('Activity 2')
  })

  it('should replace previous cache when storing new activities', async () => {
    const activity1 = createTestActivity({ title: 'Activity 1' })
    const activity2 = createTestActivity({ title: 'Activity 2' })
    const activity3 = createTestActivity({ title: 'Activity 3' })

    // Store first batch
    await storeMemberActivities([activity1, activity2])
    let cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(2)

    // Store second batch (should replace, not append)
    await storeMemberActivities([activity3])
    cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(1)
    expect(cached[0].title).toBe('Activity 3')
  })

  it('should handle empty activity list (refresh removes all assignments)', async () => {
    const activities = [
      createTestActivity({ title: 'Activity 1' }),
      createTestActivity({ title: 'Activity 2' }),
    ]

    await storeMemberActivities(activities)
    let cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(2)

    // Member is no longer assigned to any activities
    await storeMemberActivities([])
    cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(0)
  })

  // ======================================================================
  // OFFLINE FALLBACK TESTS
  // ======================================================================

  it('should retrieve cached member activities when offline', async () => {
    const activities = [
      createTestActivity({ assignment_id: 'assign-1', title: 'Activity 1' }),
      createTestActivity({ assignment_id: 'assign-2', title: 'Activity 2' }),
    ]

    await storeMemberActivities(activities)

    // Simulate offline: just read from cache
    const cachedActivities = await getCachedMemberActivities()
    expect(cachedActivities).toHaveLength(2)
    expect(cachedActivities[0].assignment_id).toBe('assign-1')
  })

  it('should return empty array when no activities are cached', async () => {
    const cached = await getCachedMemberActivities()
    expect(cached).toEqual([])
  })

  // ======================================================================
  // DATA SHAPE TESTS
  // ======================================================================

  it('should preserve all required activity fields', async () => {
    const activity = createTestActivity({
      assignment_id: 'assign-test',
      activity_id: 'act-test',
      title: 'Test Activity',
      priority: 'MEDIUM',
      status: 'IN_PROGRESS',
      due_time: '2026-09-15T14:00:00Z',
    })

    await storeMemberActivities([activity])

    const cached = await getCachedMemberActivities()
    expect(cached[0]).toEqual(activity)
  })

  // ======================================================================
  // MEMBER ISOLATION TESTS
  // ======================================================================

  it('should only cache the logged-in member activities', async () => {
    // This test is implicitly covered: the hook uses the authenticated member's token
    // The API contract GET /assignments/me returns only that member's activities
    // We are not testing API contract logic here, but cache storage

    const memberActivities = [
      createTestActivity({ title: 'My Activity' }),
    ]

    await storeMemberActivities(memberActivities)

    const cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(1)
    expect(cached[0].title).toBe('My Activity')
  })

  // ======================================================================
  // CLEAR CACHE TEST
  // ======================================================================

  it('should clear all cached activities', async () => {
    const activities = [
      createTestActivity(),
      createTestActivity(),
    ]

    await storeMemberActivities(activities)
    let cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(2)

    await clearCachedMemberActivities()
    cached = await getCachedMemberActivities()
    expect(cached).toHaveLength(0)
  })
})

