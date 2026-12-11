import { describe, it, expect } from 'vitest'
import {
  exportReportSchema,
  reportFiltersSchema,
  generateReportSchema,
} from './reporting.ts'

describe('Reporting Validation', () => {
  describe('Export Report Validation', () => {
    it('should validate complete export request', () => {
      const data = {
        event_id: 'evt1',
        format: 'csv' as const,
        include_timeline: true,
        include_statistics: true,
        include_participant_details: true,
      }
      expect(exportReportSchema.parse(data)).toBeDefined()
    })

    it('should require event_id', () => {
      const data = {
        event_id: '',
        format: 'csv' as const,
      }
      expect(() => exportReportSchema.parse(data)).toThrow()
    })

    it('should require valid format', () => {
      const data = {
        event_id: 'evt1',
        format: 'docx',
      }
      expect(() => exportReportSchema.parse(data)).toThrow()
    })

    it('should accept all formats', () => {
      const formats = ['csv', 'pdf', 'json', 'xlsx'] as const
      formats.forEach((format) => {
        const data = {
          event_id: 'evt1',
          format,
        }
        expect(exportReportSchema.parse(data)).toBeDefined()
      })
    })

    it('should allow boolean flags', () => {
      const data = {
        event_id: 'evt1',
        format: 'pdf' as const,
        include_timeline: false,
        include_statistics: false,
        include_participant_details: false,
      }
      expect(exportReportSchema.parse(data)).toBeDefined()
    })
  })

  describe('Report Filters Validation', () => {
    it('should validate complete filters', () => {
      const data = {
        event_id: 'evt1',
        start_date: '2024-12-01T00:00:00Z',
        end_date: '2024-12-31T23:59:59Z',
        attendance_outcome: 'verified' as const,
        location_verified: true,
        photo_verified: true,
        search_query: 'John',
      }
      expect(reportFiltersSchema.parse(data)).toBeDefined()
    })

    it('should allow empty filters', () => {
      const data = {}
      expect(reportFiltersSchema.parse(data)).toBeDefined()
    })

    it('should validate outcome values', () => {
      const outcomes = ['verified', 'manual_override', 'rejected', 'no_show', 'pending'] as const
      outcomes.forEach((outcome) => {
        const data = { attendance_outcome: outcome }
        expect(reportFiltersSchema.parse(data)).toBeDefined()
      })
    })

    it('should reject invalid outcome', () => {
      const data = {
        attendance_outcome: 'invalid',
      }
      expect(() => reportFiltersSchema.parse(data)).toThrow()
    })

    it('should validate search query length', () => {
      const data = {
        search_query: 'a'.repeat(101),
      }
      expect(() => reportFiltersSchema.parse(data)).toThrow()
    })

    it('should allow boolean verification flags', () => {
      const data = {
        location_verified: true,
        photo_verified: false,
      }
      expect(reportFiltersSchema.parse(data)).toBeDefined()
    })
  })

  describe('Generate Report Validation', () => {
    it('should validate complete report generation request', () => {
      const data = {
        event_id: 'evt1',
        include_timeline: true,
        include_statistics: true,
        filters: {
          attendance_outcome: 'verified' as const,
          location_verified: true,
        },
      }
      expect(generateReportSchema.parse(data)).toBeDefined()
    })

    it('should require event_id', () => {
      const data = {
        event_id: '',
      }
      expect(() => generateReportSchema.parse(data)).toThrow()
    })

    it('should allow minimal request', () => {
      const data = {
        event_id: 'evt1',
      }
      expect(generateReportSchema.parse(data)).toBeDefined()
    })

    it('should validate nested filters', () => {
      const data = {
        event_id: 'evt1',
        filters: {
          start_date: '2024-12-01T00:00:00Z',
          end_date: '2024-12-31T23:59:59Z',
        },
      }
      expect(generateReportSchema.parse(data)).toBeDefined()
    })

    it('should allow boolean flags', () => {
      const data = {
        event_id: 'evt1',
        include_timeline: false,
        include_statistics: false,
      }
      expect(generateReportSchema.parse(data)).toBeDefined()
    })
  })
})
