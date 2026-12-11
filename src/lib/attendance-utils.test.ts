import { describe, it, expect } from 'vitest'
import {
  getAttendanceStatusLabel,
  getAttendanceStatusColor,
  calculateDistance,
  formatDuration,
  isCheckInAllowed,
  getCheckInStatusMessage,
} from './attendance-utils'
import type { AttendanceStatus } from '@/types/attendance'

/**
 * Tests for attendance utilities per API_contract.md.
 * Contract-compliant statuses: present, late, pending_verification, rejected.
 */
describe('Attendance Utilities', () => {
  describe('Status Formatting', () => {
    it('should return correct status labels for contract statuses', () => {
      expect(getAttendanceStatusLabel('present')).toBe('Present')
      expect(getAttendanceStatusLabel('late')).toBe('Late')
      expect(getAttendanceStatusLabel('pending_verification')).toBe('Pending Verification')
      expect(getAttendanceStatusLabel('rejected')).toBe('Rejected')
    })

    it('should return correct status color classes', () => {
      expect(getAttendanceStatusColor('present')).toContain('green')
      expect(getAttendanceStatusColor('late')).toContain('yellow')
      expect(getAttendanceStatusColor('pending_verification')).toContain('blue')
      expect(getAttendanceStatusColor('rejected')).toContain('red')
    })

    it('should return proper Tailwind class strings', () => {
      const colors: AttendanceStatus[] = ['present', 'late', 'pending_verification', 'rejected']
      colors.forEach((status) => {
        const color = getAttendanceStatusColor(status)
        expect(typeof color).toBe('string')
        expect(color.length).toBeGreaterThan(0)
        expect(color).toMatch(/bg-\w+-\d+ text-\w+-\d+/)
      })
    })
  })

  describe('Check-In Status Messages', () => {
    it('should return appropriate message for present status', () => {
      const msg = getCheckInStatusMessage('present')
      expect(msg).toContain('checked in successfully')
      expect(msg).toContain('present')
    })

    it('should return appropriate message for late status', () => {
      const msg = getCheckInStatusMessage('late')
      expect(msg).toContain('checked in successfully')
      expect(msg).toContain('late')
    })

    it('should return appropriate message for pending_verification status', () => {
      const msg = getCheckInStatusMessage('pending_verification')
      expect(msg).toContain('received')
      expect(msg).toContain('verification')
    })

    it('should return rejection reason or default message for rejected status', () => {
      const defaultMsg = getCheckInStatusMessage('rejected')
      expect(defaultMsg).toContain('rejected')

      const customMsg = getCheckInStatusMessage('rejected', 'Outside boundary')
      expect(customMsg).toBe('Outside boundary')
    })
  })

  describe('Distance Calculation', () => {
    it('should calculate distance between two points', () => {
      const distance = calculateDistance(40.7128, -74.006, 34.0522, -118.2437)
      expect(distance).toBeGreaterThan(3700000)
      expect(distance).toBeLessThan(4100000)
    })

    it('should return 0 for same coordinates', () => {
      const distance = calculateDistance(40.7128, -74.006, 40.7128, -74.006)
      expect(distance).toBeLessThan(1)
    })

    it('should handle different hemispheres', () => {
      const distance = calculateDistance(-33.8688, 151.2093, 51.5074, -0.1278)
      expect(distance).toBeGreaterThan(16000000)
      expect(distance).toBeLessThan(18000000)
    })
  })

  describe('Duration Formatting', () => {
    it('should format minutes only', () => {
      expect(formatDuration(30)).toBe('30m')
      expect(formatDuration(45)).toBe('45m')
    })

    it('should format hours and minutes', () => {
      expect(formatDuration(60)).toBe('1h 0m')
      expect(formatDuration(90)).toBe('1h 30m')
      expect(formatDuration(125)).toBe('2h 5m')
    })

    it('should handle zero duration', () => {
      expect(formatDuration(0)).toBe('0m')
    })

    it('should handle large durations', () => {
      expect(formatDuration(1440)).toBe('24h 0m')
    })
  })

  describe('Check-In Eligibility', () => {
    it('should allow check-in during event hours', () => {
      const now = new Date()
      const start = new Date(now.getTime() - 60000)
      const end = new Date(now.getTime() + 60000)
      expect(isCheckInAllowed(start.toISOString(), end.toISOString())).toBe(true)
    })

    it('should disallow check-in before event starts', () => {
      const now = new Date()
      const start = new Date(now.getTime() + 60000)
      const end = new Date(now.getTime() + 120000)
      expect(isCheckInAllowed(start.toISOString(), end.toISOString())).toBe(false)
    })

    it('should disallow check-in after event ends (without grace period)', () => {
      const now = new Date()
      const start = new Date(now.getTime() - 120000)
      const end = new Date(now.getTime() - 60000)
      expect(isCheckInAllowed(start.toISOString(), end.toISOString(), 0)).toBe(false)
    })

    it('should allow check-in during grace period', () => {
      const now = new Date()
      const start = new Date(now.getTime() - 120000)
      const end = new Date(now.getTime() - 30000)
      expect(isCheckInAllowed(start.toISOString(), end.toISOString(), 5)).toBe(true)
    })

    it('should disallow check-in after grace period expires', () => {
      const now = new Date()
      const start = new Date(now.getTime() - 600000)
      const end = new Date(now.getTime() - 300000)
      expect(isCheckInAllowed(start.toISOString(), end.toISOString(), 1)).toBe(false)
    })
  })
})
