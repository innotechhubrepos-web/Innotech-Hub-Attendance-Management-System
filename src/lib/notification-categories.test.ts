import { describe, it, expect } from 'vitest'
import {
  getNotificationCategory,
  getNotificationCategoryLabel,
  isCriticalNotification,
  NOTIFICATION_CATEGORIES,
  type NotificationCategory,
} from './notification-categories'

describe('getNotificationCategory', () => {
  it.each<[string, NotificationCategory]>([
    ['CHECK_IN', 'attendance'],
    ['CHECK_OUT_SUCCESS', 'attendance'],
    ['LEFT_BOUNDARY', 'attendance'],
    ['RETURNED', 'attendance'],
    ['EVENT_CANCELLED', 'event'],
    ['EVENT_REMINDER', 'reminder'],
    ['ACTIVITY_ASSIGNED', 'activity'],
    ['ACTIVITY_NEEDS_CHANGES', 'activity'],
    ['EMERGENCY', 'approval'],
    ['EMERGENCY_APPROVED', 'approval'],
    ['EMERGENCY_REJECTED', 'approval'],
    ['BLOCKED', 'administrative'],
    ['GENERAL', 'administrative'],
    ['SYSTEM', 'system'],
    ['GPS_DISCONNECTED', 'system'],
  ])('maps %s to %s', (type, category) => {
    expect(getNotificationCategory(type)).toBe(category)
  })

  it('keeps events and reminders distinct', () => {
    expect(getNotificationCategory('EVENT_CREATED')).toBe('event')
    expect(getNotificationCategory('EVENT_REMINDER')).toBe('reminder')
  })

  it('buckets an unknown type as system rather than dropping it', () => {
    expect(getNotificationCategory('SOME_NEW_BACKEND_TYPE')).toBe('system')
    expect(getNotificationCategory('')).toBe('system')
  })

  it('assigns every category at least one raw type (no dead filters except by design)', () => {
    const covered = new Set(
      NOTIFICATION_CATEGORIES.map((c) => c.value),
    )
    // Sanity: the mapping produces each declared category from a real type.
    const produced = new Set<NotificationCategory>(
      [
        'CHECK_IN',
        'EVENT_CREATED',
        'ACTIVITY_ASSIGNED',
        'EMERGENCY',
        'EVENT_REMINDER',
        'BLOCKED',
        'SYSTEM',
      ].map(getNotificationCategory),
    )
    expect(produced).toEqual(covered)
  })
})

describe('getNotificationCategoryLabel', () => {
  it('returns the human label', () => {
    expect(getNotificationCategoryLabel('approval')).toBe('Approvals')
    expect(getNotificationCategoryLabel('reminder')).toBe('Reminders')
  })
})

describe('isCriticalNotification', () => {
  it.each(['BLOCKED', 'EMERGENCY', 'EMERGENCY_REJECTED', 'ACTIVITY_NEEDS_CHANGES', 'EVENT_CANCELLED'])(
    '%s is critical',
    (type) => {
      expect(isCriticalNotification(type)).toBe(true)
    },
  )

  it.each(['CHECK_IN', 'EMERGENCY_APPROVED', 'EVENT_REMINDER', 'SYSTEM', 'ACTIVITY_VERIFIED'])(
    '%s is not critical',
    (type) => {
      expect(isCriticalNotification(type)).toBe(false)
    },
  )
})
