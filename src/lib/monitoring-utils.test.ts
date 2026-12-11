import { describe, it, expect } from 'vitest'
import {
  getPresenceStateLabel,
  getPresenceStateColor,
  getTimelineEventLabel,
  getTimelineEventIcon,
  getTimelineEventColor,
  formatPresenceDuration,
  formatMonitoringTime,
  getWarningLevelDisplay,
} from './monitoring-utils'
import type { TimelineEventType } from '@/types/monitoring'

describe('Monitoring Utilities', () => {
  describe('getPresenceStateLabel', () => {
    it('returns correct label for present state', () => {
      expect(getPresenceStateLabel('present')).toBe('Present')
    })

    it('returns correct label for temporarily_absent state', () => {
      expect(getPresenceStateLabel('temporarily_absent')).toBe('Temporarily Absent')
    })

    it('returns correct label for left state', () => {
      expect(getPresenceStateLabel('left')).toBe('Left')
    })

    it('returns correct label for unknown state', () => {
      expect(getPresenceStateLabel('unknown')).toBe('Unknown')
    })
  })

  describe('getPresenceStateColor', () => {
    it('returns green color for present', () => {
      expect(getPresenceStateColor('present')).toBe('bg-green-100 text-green-800')
    })

    it('returns yellow color for temporarily_absent', () => {
      expect(getPresenceStateColor('temporarily_absent')).toBe('bg-yellow-100 text-yellow-800')
    })

    it('returns red color for left', () => {
      expect(getPresenceStateColor('left')).toBe('bg-red-100 text-red-800')
    })

    it('returns gray color for unknown', () => {
      expect(getPresenceStateColor('unknown')).toBe('bg-gray-100 text-gray-800')
    })
  })

  describe('getTimelineEventLabel', () => {
    const eventTypes: TimelineEventType[] = ['checked_in', 'left_boundary', 'returned_boundary', 'check_out', 'system_message', 'admin_remark']

    it.each(eventTypes)('returns correct label for %s event', (eventType) => {
      const label = getTimelineEventLabel(eventType)
      expect(label).toBeTruthy()
      expect(typeof label).toBe('string')
    })
  })

  describe('getTimelineEventIcon', () => {
    const eventTypes: TimelineEventType[] = ['checked_in', 'left_boundary', 'returned_boundary', 'check_out', 'system_message', 'admin_remark']

    it.each(eventTypes)('returns icon for %s event', (eventType) => {
      const icon = getTimelineEventIcon(eventType)
      expect(icon).toBeTruthy()
      expect(typeof icon).toBe('string')
    })
  })

  describe('getTimelineEventColor', () => {
    const eventTypes: TimelineEventType[] = ['checked_in', 'left_boundary', 'returned_boundary', 'check_out', 'system_message', 'admin_remark']

    it.each(eventTypes)('returns color class for %s event', (eventType) => {
      const color = getTimelineEventColor(eventType)
      expect(color).toMatch(/^text-/)
    })
  })

  describe('formatPresenceDuration', () => {
    it('formats seconds only', () => {
      expect(formatPresenceDuration(45)).toBe('45s')
    })

    it('formats minutes and seconds', () => {
      expect(formatPresenceDuration(125)).toBe('2m 5s')
    })

    it('formats hours, minutes, and seconds', () => {
      expect(formatPresenceDuration(3665)).toBe('1h 1m 5s')
    })

    it('handles zero seconds', () => {
      expect(formatPresenceDuration(0)).toBe('0s')
    })

    it('handles large durations', () => {
      expect(formatPresenceDuration(36000)).toContain('h')
    })
  })

  describe('formatMonitoringTime', () => {
    it('formats ISO string to locale time', () => {
      const isoString = '2024-01-15T14:30:45.000Z'
      const formatted = formatMonitoringTime(isoString)
      expect(formatted).toBeTruthy()
      expect(formatted).toMatch(/\d{2}:\d{2}:\d{2}/)
    })

    it('handles different ISO strings', () => {
      const time1 = formatMonitoringTime('2024-01-15T09:00:00.000Z')
      const time2 = formatMonitoringTime('2024-01-15T14:00:00.000Z')
      expect(time1).not.toBe(time2)
    })
  })

  describe('getWarningLevelDisplay', () => {
    it('returns OK for no warning', () => {
      const display = getWarningLevelDisplay('none')
      expect(display.label).toBe('OK')
      expect(display.color).toBe('text-green-600')
    })

    it('returns Away Warning for away_warning', () => {
      const display = getWarningLevelDisplay('away_warning')
      expect(display.label).toBe('Away Warning')
      expect(display.color).toBe('text-yellow-600')
    })

    it('returns Extended Absence for extended_absence', () => {
      const display = getWarningLevelDisplay('extended_absence')
      expect(display.label).toBe('Extended Absence')
      expect(display.color).toBe('text-red-600')
    })

    it('returns OK for undefined', () => {
      const display = getWarningLevelDisplay(undefined)
      expect(display.label).toBe('OK')
    })
  })
})
