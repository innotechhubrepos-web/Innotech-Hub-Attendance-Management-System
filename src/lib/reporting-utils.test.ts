import { describe, it, expect } from 'vitest'
import {
  getReportFormatLabel,
  getReportFileExtension,
  formatPercentage,
  formatNumber,
  formatReportDateTime,
  formatReportDate,
  formatDuration,
  getExportProgressLabel,
  isExportInProgress,
  isExportReady,
  isExportFailed,
  generateReportFilename,
  isDateRangeValid,
  getMetricPeriodLabel,
} from './reporting-utils'

/**
 * Tests for reporting utilities (Phase 1).
 * Phase 1: CSV/XLSX sync exports only.
 * PDF and JSON exports are forbidden.
 */
describe('Reporting Utilities (Phase 1)', () => {
  describe('Report Format Labels', () => {
    it('returns label for CSV', () => {
      expect(getReportFormatLabel('csv')).toBe('CSV')
    })

    it('returns label for XLSX', () => {
      expect(getReportFormatLabel('xlsx')).toBe('Excel')
    })

    it('returns correct extension for CSV', () => {
      expect(getReportFileExtension('csv')).toBe('.csv')
    })

    it('returns correct extension for XLSX', () => {
      expect(getReportFileExtension('xlsx')).toBe('.xlsx')
    })
  })

  describe('Number Formatting', () => {
    it('formats percentage correctly', () => {
      expect(formatPercentage(0.5)).toBe('50.0%')
      expect(formatPercentage(0.333)).toBe('33.3%')
      expect(formatPercentage(1)).toBe('100.0%')
    })

    it('formats percentage with custom decimals', () => {
      expect(formatPercentage(0.5555, 2)).toBe('55.55%')
      expect(formatPercentage(0.5555, 0)).toBe('56%')
    })

    it('formats large numbers with separators', () => {
      expect(formatNumber(1000)).toBe('1,000')
      expect(formatNumber(1000000)).toBe('1,000,000')
      expect(formatNumber(123)).toBe('123')
    })
  })

  describe('Date/Time Formatting', () => {
    it('formats ISO datetime to readable format', () => {
      const result = formatReportDateTime('2024-12-01T10:30:00Z')
      expect(result).toMatch(/Dec.*2024/)
      expect(result).toMatch(/\d{1,2}:\d{2}/)
    })

    it('formats ISO date to date only', () => {
      const result = formatReportDate('2024-12-01T10:30:00Z')
      expect(result).toMatch(/Dec.*2024/)
    })

    it('formats duration in minutes', () => {
      expect(formatDuration(30)).toBe('30m')
      expect(formatDuration(90)).toBe('1h 30m')
      expect(formatDuration(120)).toBe('2h 0m')
    })
  })

  describe('Export Progress (Phase 2+ only)', () => {
    it('returns appropriate progress label', () => {
      expect(getExportProgressLabel(0)).toBe('Starting...')
      expect(getExportProgressLabel(25)).toBe('Processing...')
      expect(getExportProgressLabel(50)).toBe('Processing...')
      expect(getExportProgressLabel(75)).toBe('Finalizing...')
      expect(getExportProgressLabel(100)).toBe('Complete')
    })

    it('detects in-progress exports', () => {
      expect(isExportInProgress('queued')).toBe(true)
      expect(isExportInProgress('processing')).toBe(true)
      expect(isExportInProgress('completed')).toBe(false)
    })

    it('detects ready exports', () => {
      expect(isExportReady('completed')).toBe(true)
      expect(isExportReady('processing')).toBe(false)
      expect(isExportReady('failed')).toBe(false)
    })

    it('detects failed exports', () => {
      expect(isExportFailed('failed')).toBe(true)
      expect(isExportFailed('completed')).toBe(false)
      expect(isExportFailed('processing')).toBe(false)
    })
  })

  describe('Filename Generation (Phase 1: CSV/XLSX only)', () => {
    it('generates valid CSV filename', () => {
      const filename = generateReportFilename('Community Cleanup', 'csv')
      expect(filename).toMatch(/community-cleanup-\d{4}-\d{2}-\d{2}\.csv/)
    })

    it('generates valid XLSX filename', () => {
      const filename = generateReportFilename('Community Cleanup', 'xlsx')
      expect(filename).toMatch(/community-cleanup-\d{4}-\d{2}-\d{2}\.xlsx/)
    })

    it('handles special characters in event name', () => {
      const filename = generateReportFilename('Event & Cleanup (2024)', 'csv')
      expect(filename).toContain('.csv')
      expect(filename).not.toMatch(/[&()]/g)
    })

    it('removes leading/trailing dashes from filename', () => {
      const filename = generateReportFilename('---Event---', 'xlsx')
      expect(filename).not.toMatch(/^-/)
      expect(filename).not.toMatch(/-\.\w+$/)
    })
  })

  describe('Date Range Validation', () => {
    it('validates date ranges', () => {
      expect(isDateRangeValid('2024-12-01', '2024-12-31')).toBe(true)
      expect(isDateRangeValid('2024-12-31', '2024-12-01')).toBe(false)
      expect(isDateRangeValid('2024-12-01', '2024-12-01')).toBe(true)
    })

    it('allows missing dates', () => {
      expect(isDateRangeValid(undefined, '2024-12-31')).toBe(true)
      expect(isDateRangeValid('2024-12-01', undefined)).toBe(true)
      expect(isDateRangeValid(undefined, undefined)).toBe(true)
    })
  })

  describe('Period Labels', () => {
    it('generates label for single day', () => {
      const label = getMetricPeriodLabel('2024-12-01T00:00:00Z', '2024-12-01T23:59:59Z')
      expect(label).toContain('Dec')
      expect(label).toContain('1')
      expect(label).toContain('2024')
    })

    it('generates label for same month', () => {
      const label = getMetricPeriodLabel('2024-12-01T00:00:00Z', '2024-12-15T23:59:59Z')
      expect(label).toContain('December')
      expect(label).toContain('2024')
    })

    it('generates label for different months', () => {
      const label = getMetricPeriodLabel('2024-11-15T00:00:00Z', '2024-12-15T23:59:59Z')
      expect(label).toContain('Nov')
      expect(label).toContain('Dec')
    })
  })
})
