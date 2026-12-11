import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import {
  formatEventDateTime,
  formatEventDate,
  formatEventTime,
  getEventStatusLabel,
  getEventStatusColor,
  isEventActive,
  hasEventStarted,
  hasEventEnded,
  getTimeUntilEventEnd,
} from './event-utils'

describe('Event Utilities', () => {
  describe('Date/Time Formatting', () => {
    it('should format ISO datetime to readable format', () => {
      const result = formatEventDateTime('2024-12-01T10:30:00Z')
      expect(result).toMatch(/Dec.*2024/)
      expect(result).toMatch(/\d{1,2}:\d{2}/)
    })

    it('should format ISO date to date only', () => {
      const result = formatEventDate('2024-12-01T10:30:00Z')
      expect(result).toMatch(/Dec.*2024/)
      expect(result).toMatch(/1/)
    })

    it('should format ISO time to time only', () => {
      const result = formatEventTime('2024-12-01T10:30:00Z')
      expect(result).toMatch(/\d{1,2}:\d{2}/)
    })
  })

  describe('Status Formatting', () => {
    it('should return correct status label', () => {
      expect(getEventStatusLabel('scheduled')).toBe('Scheduled')
      expect(getEventStatusLabel('open')).toBe('Open')
      expect(getEventStatusLabel('closed')).toBe('Closed')
    })

    it('should return status color classes', () => {
      expect(getEventStatusColor('scheduled')).toContain('amber')
      expect(getEventStatusColor('open')).toContain('green')
      expect(getEventStatusColor('closed')).toContain('slate')
    })
  })

  describe('Event State Checks', () => {
    beforeEach(() => {
      vi.useFakeTimers()
      vi.setSystemTime(new Date('2024-12-01T11:00:00Z'))
    })

    afterEach(() => {
      vi.useRealTimers()
    })

    it('should detect active event', () => {
      expect(isEventActive('2024-12-01T10:00:00Z', '2024-12-01T12:00:00Z')).toBe(true)
    })

    it('should detect non-active event (not started)', () => {
      expect(isEventActive('2024-12-01T12:00:00Z', '2024-12-01T14:00:00Z')).toBe(false)
    })

    it('should detect non-active event (already ended)', () => {
      expect(isEventActive('2024-12-01T09:00:00Z', '2024-12-01T10:00:00Z')).toBe(false)
    })

    it('should detect if event has started', () => {
      expect(hasEventStarted('2024-12-01T10:00:00Z')).toBe(true)
      expect(hasEventStarted('2024-12-01T12:00:00Z')).toBe(false)
    })

    it('should detect if event has ended', () => {
      expect(hasEventEnded('2024-12-01T10:00:00Z')).toBe(true)
      expect(hasEventEnded('2024-12-01T12:00:00Z')).toBe(false)
    })

    it('should calculate time until event end', () => {
      expect(getTimeUntilEventEnd('2024-12-01T12:00:00Z')).toContain('remaining')
      expect(getTimeUntilEventEnd('2024-12-01T10:00:00Z')).toBe('Ended')
    })
  })
})
