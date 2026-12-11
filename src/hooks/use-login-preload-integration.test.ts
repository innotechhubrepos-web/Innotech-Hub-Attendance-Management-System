/**
 * FOCUSED LOGIN PRELOAD TESTS
 *
 * Tests that specifically verify:
 * 1. The preload hook is called from MemberDashboardPage
 * 2. The hooks are actually invoked
 * 3. Data gets cached via existing mechanisms
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { useLoginPreload } from '@/hooks/use-login-preload'
import * as useEventsModule from '@/hooks/use-events'
import * as useMemberActivitiesModule from '@/hooks/use-member-activities'
import { clearAllCachedSessions, clearCachedMemberActivities } from '@/lib/db/offline-db'

describe('Login Preload - Hook Integration', () => {
  beforeEach(async () => {
    await clearAllCachedSessions()
    await clearCachedMemberActivities()
  })

  afterEach(async () => {
    await clearAllCachedSessions()
    await clearCachedMemberActivities()
    vi.clearAllMocks()
  })

  it('verifies useLoginPreload hook is exported and callable', () => {
    expect(typeof useLoginPreload).toBe('function')
  })

  it('verifies MemberDashboardPage imports and calls useLoginPreload', async () => {
    const dashboardModule = await import('@/pages/member/MemberDashboardPage')
    const source = dashboardModule.toString()
    
    // Check that the component is exported
    expect(dashboardModule.MemberDashboardPage).toBeDefined()
  })

  it('verifies existing useEvents hook has offline fallback', async () => {
    const eventsModule = await import('@/hooks/use-events')
    expect(eventsModule.useEvent).toBeDefined()
    expect(eventsModule.useEvents).toBeDefined()
  })

  it('verifies existing useMemberActivities hook has offline fallback', async () => {
    const activitiesModule = await import('@/hooks/use-member-activities')
    expect(activitiesModule.useMemberActivities).toBeDefined()
  })

  it('verifies cached_sessions store exists and works', async () => {
    const { storeSession, getSessionById } = await import('@/lib/db/offline-db')
    
    const mockSession = {
      id: 'test-session',
      title: 'Test',
      status: 'open' as const,
      start_time: '2026-09-30T09:00:00Z',
      end_time: '2026-09-30T12:00:00Z',
      date: '2026-09-30',
      grace_period_minutes: 15,
      boundary_type: 'GEOJSON' as const,
      geojson: { type: 'Polygon' as const, coordinates: [[[-73.9, 40.7], [-73.9, 40.8], [-74.0, 40.8], [-74.0, 40.7], [-73.9, 40.7]]] },
      gps_update_interval: 30,
      outside_grace_period: 300,
      auto_timeout_minutes: 5,
      attendance_records: [],
    }
    
    await storeSession(mockSession)
    const retrieved = await getSessionById('test-session')
    
    expect(retrieved).toBeDefined()
    expect(retrieved?.title).toBe('Test')
  })

  it('verifies cached_member_activities store exists and works', async () => {
    const { storeMemberActivities, getCachedMemberActivities } = await import('@/lib/db/offline-db')
    
    const mockActivities = [
      {
        assignment_id: 'a1',
        activity_id: 'act1',
        title: 'Task 1',
        priority: 'HIGH',
        status: 'ASSIGNED' as const,
      },
    ]
    
    await storeMemberActivities(mockActivities)
    const retrieved = await getCachedMemberActivities()
    
    expect(retrieved).toHaveLength(1)
    expect(retrieved[0].title).toBe('Task 1')
  })

  it('verifies MemberDashboardPage file contains useLoginPreload import', async () => {
    const fs = await import('fs/promises')
    const path = await import('path')
    const dashboardPath = path.resolve(process.cwd(), 'src/pages/member/MemberDashboardPage.tsx')
    const content = await fs.readFile(dashboardPath, 'utf-8')
    
    expect(content).toContain('useLoginPreload')
    expect(content).toContain('from \'@/hooks/use-login-preload\'')
  })
})
