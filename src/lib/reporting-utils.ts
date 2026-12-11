/**
 * Report utility functions (Phase 1).
 * CSV/XLSX sync exports only. PDF and JSON are forbidden per contract.
 */

/**
 * Get human-readable label for report format (Phase 1: CSV/XLSX only).
 */
export function getReportFormatLabel(format: 'csv' | 'xlsx'): string {
  const labels: Record<'csv' | 'xlsx', string> = {
    csv: 'CSV',
    xlsx: 'Excel',
  }
  return labels[format]
}

/**
 * Get file extension for report format (Phase 1: CSV/XLSX only).
 */
export function getReportFileExtension(format: 'csv' | 'xlsx'): string {
  const extensions: Record<'csv' | 'xlsx', string> = {
    csv: '.csv',
    xlsx: '.xlsx',
  }
  return extensions[format]
}

/**
 * Format percentage value for display.
 */
export function formatPercentage(value: number, decimals: number = 1): string {
  return `${(value * 100).toFixed(decimals)}%`
}

/**
 * Format large number with thousands separator.
 */
export function formatNumber(value: number): string {
  return value.toLocaleString('en-US')
}

/**
 * Format ISO datetime to readable format.
 */
export function formatReportDateTime(isoString: string): string {
  const date = new Date(isoString)
  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

/**
 * Format ISO date to readable format.
 */
export function formatReportDate(isoString: string): string {
  const date = new Date(isoString)
  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

/**
 * Format duration in minutes to readable format.
 */
export function formatDuration(minutes: number): string {
  if (minutes < 60) {
    return `${minutes}m`
  }
  const hours = Math.floor(minutes / 60)
  const mins = minutes % 60
  return `${hours}h ${mins}m`
}

/**
 * MILESTONE 10: Format attendance duration for display.
 * Example: "1h 30m", "45m", "2h"
 */
export function formatAttendanceDuration(minutes: number): string {
  if (minutes < 60) {
    return `${minutes}m`
  }
  const hours = Math.floor(minutes / 60)
  const mins = minutes % 60
  if (mins === 0) {
    return `${hours}h`
  }
  return `${hours}h ${mins}m`
}

/**
 * MILESTONE 10: Get early checkout status display label.
 */
export function getEarlyCheckoutStatusLabel(status?: 'pending' | 'approved' | 'rejected'): string {
  if (!status) return 'N/A'
  const labels: Record<'pending' | 'approved' | 'rejected', string> = {
    pending: 'Awaiting Approval',
    approved: 'Approved',
    rejected: 'Rejected',
  }
  return labels[status]
}

/**
 * Get export progress display label (Phase 2+ async only).
 */
export function getExportProgressLabel(progress: number): string {
  if (progress === 0) return 'Starting...'
  if (progress < 75) return 'Processing...'
  if (progress < 100) return 'Finalizing...'
  return 'Complete'
}

/**
 * Check if export is still in progress (Phase 2+ async only).
 */
export function isExportInProgress(status: string): boolean {
  return status === 'queued' || status === 'processing'
}

/**
 * Check if export is complete and ready for download (Phase 2+ async only).
 */
export function isExportReady(status: string): boolean {
  return status === 'completed'
}

/**
 * Check if export failed (Phase 2+ async only).
 */
export function isExportFailed(status: string): boolean {
  return status === 'failed'
}

/**
 * Generate report filename with timestamp.
 */
export function generateReportFilename(eventName: string, format: 'csv' | 'xlsx'): string {
  const timestamp = new Date().toISOString().split('T')[0] // YYYY-MM-DD
  const cleanName = eventName
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
  const extension = getReportFileExtension(format)
  return `${cleanName}-${timestamp}${extension}`
}

/**
 * Check if date range is valid.
 */
export function isDateRangeValid(startDate?: string, endDate?: string): boolean {
  if (!startDate || !endDate) return true
  return new Date(startDate) <= new Date(endDate)
}

/**
 * Get display name for metric period.
 */
export function getMetricPeriodLabel(startDate: string, endDate: string): string {
  const start = new Date(startDate)
  const end = new Date(endDate)
  
  // Compare dates in UTC to avoid timezone issues
  const startUTC = new Date(start.getUTCFullYear(), start.getUTCMonth(), start.getUTCDate())
  const endUTC = new Date(end.getUTCFullYear(), end.getUTCMonth(), end.getUTCDate())
  
  const sameDay = startUTC.getTime() === endUTC.getTime()
  const sameMonth = start.getUTCMonth() === end.getUTCMonth() && start.getUTCFullYear() === end.getUTCFullYear()

  if (sameDay) {
    return start.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
  } else if (sameMonth) {
    return start.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })
  } else {
    return `${start.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })} - ${end.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}`
  }
}
