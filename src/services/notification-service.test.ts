/**
 * notificationService — per API_contract.md → Notifications.
 * Verifies path, method, and envelope unwrap for the endpoints.
 * The primary purpose of this file is to cover the newly added
 * GET /notifications/{notificationId} detail endpoint; the existing methods
 * are exercised elsewhere by contract-endpoints.test.ts.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { notificationService } from './notification-service'
import { api } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
}))

describe('notificationService.list (GET /notifications)', () => {
  beforeEach(() => vi.clearAllMocks())

  it('returns empty array when no notifications', async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        success: true,
        message: 'Notifications retrieved successfully.',
        data: [],
      },
    })

    const result = await notificationService.list()

    expect(api.get).toHaveBeenCalledWith('/notifications', { params: undefined })
    expect(result).toEqual([])
  })

  it('returns array of notifications with correct status field', async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        success: true,
        message: 'Notifications retrieved successfully.',
        data: [
          {
            id: 'ntf-1',
            type: 'EMERGENCY_APPROVED',
            title: 'Emergency Leave Approved',
            message: 'Your emergency leave request has been approved.',
            status: 'UNREAD',
            created_at: '2026-08-01T10:30:00Z',
          },
          {
            id: 'ntf-2',
            type: 'ACTIVITY_ASSIGNED',
            title: 'Activity Assigned',
            message: 'You have been assigned to a new activity.',
            status: 'UNREAD',
            created_at: '2026-08-02T09:00:00Z',
          },
        ],
      },
    })

    const result = await notificationService.list()

    expect(api.get).toHaveBeenCalledWith('/notifications', { params: undefined })
    expect(result).toHaveLength(2)
    expect(result[0].status).toBe('UNREAD')
    expect(result[1].status).toBe('UNREAD')
  })

  it('filters notifications by status', async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        success: true,
        message: 'Notifications retrieved successfully.',
        data: [
          {
            id: 'ntf-1',
            type: 'EMERGENCY_APPROVED',
            title: 'Emergency Leave Approved',
            message: 'Your emergency leave request has been approved.',
            status: 'UNREAD',
            created_at: '2026-08-01T10:30:00Z',
          },
        ],
      },
    })

    const result = await notificationService.list({ status: 'UNREAD' })

    expect(api.get).toHaveBeenCalledWith('/notifications', { params: { status: 'UNREAD' } })
    expect(result).toHaveLength(1)
    expect(result[0].status).toBe('UNREAD')
  })

  it('degrades gracefully when validation fails', async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        success: true,
        message: 'ok',
        data: { items: [] }, // Wrong format: object instead of array
      },
    })

    const result = await notificationService.list()

    // parseResponseSafe catches error and returns fallback
    expect(result).toEqual([])
  })
})

describe('notificationService.get (GET /notifications/{notificationId})', () => {
  beforeEach(() => vi.clearAllMocks())

  it('calls the id-scoped path and unwraps the envelope', async () => {
    const notification = {
      id: 'ntf-1',
      type: 'EVENT_REMINDER',
      title: 'Upcoming Event',
      message: 'Workshop begins in 30 minutes.',
      status: 'UNREAD',
      created_at: '2026-08-01T08:30:00Z',
    }
    vi.mocked(api.get).mockResolvedValue({
      data: {
        success: true,
        message: 'Notification retrieved successfully.',
        data: notification,
      },
    })

    const result = await notificationService.get('ntf-1')

    expect(api.get).toHaveBeenCalledWith('/notifications/ntf-1')
    expect(result).toEqual(notification)
  })

  it('accepts a passthrough of extra server-supplied fields', async () => {
    const notification = {
      id: 'ntf-2',
      type: 'BLOCKED',
      title: 'You have been blocked',
      message: 'See details.',
      status: 'READ' as const,
      created_at: '2026-08-05T09:00:00Z',
      // extra field the contract does not enumerate — schema uses passthrough
      severity: 'HIGH',
    }
    vi.mocked(api.get).mockResolvedValue({
      data: { success: true, message: 'ok', data: notification },
    })

    const result = await notificationService.get('ntf-2')

    expect(api.get).toHaveBeenCalledWith('/notifications/ntf-2')
    // Passthrough retains the extra field on the returned object.
    expect(result).toMatchObject({
      id: 'ntf-2',
      type: 'BLOCKED',
      title: 'You have been blocked',
      status: 'READ',
    })
  })

  it('throws ResponseValidationError when the payload violates the shape', async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: { success: true, message: 'ok', data: { id: 'ntf-3' /* missing required fields */ } },
    })

    await expect(notificationService.get('ntf-3')).rejects.toThrow(/unexpected response/i)
  })
})
