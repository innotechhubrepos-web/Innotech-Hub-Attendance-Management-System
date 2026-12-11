/**
 * Pure helpers for the administrator dashboard.
 *
 * Aggregation lives here (not inline in the page) so the arithmetic is
 * unit-tested and the dashboard component stays about layout. Every input is a
 * backend-generated report row — the dashboard sums what the server reports and
 * never invents an authoritative figure.
 */

import type { EventReportItem } from '@/types/reporting'

export interface AttendanceOverview {
  eventCount: number
  totalRegistered: number
  totalCheckedIn: number
  totalCheckedOut: number
  /** Fraction 0–1 across all events; 0 when nobody is registered. */
  overallCheckInRate: number
}

/**
 * Roll the per-event report up into an organisation-wide attendance overview.
 *
 * The rate is computed from the summed totals, not by averaging per-event
 * rates — a mean of rates would weight a 2-person session the same as a
 * 200-person one and misstate the real figure.
 */
export function summariseEventsReport(
  rows: readonly EventReportItem[],
): AttendanceOverview {
  const totals = rows.reduce(
    (acc, row) => {
      acc.totalRegistered += row.registered_volunteers
      acc.totalCheckedIn += row.checked_in
      acc.totalCheckedOut += row.checked_out
      return acc
    },
    { totalRegistered: 0, totalCheckedIn: 0, totalCheckedOut: 0 },
  )

  return {
    eventCount: rows.length,
    ...totals,
    overallCheckInRate:
      totals.totalRegistered > 0 ? totals.totalCheckedIn / totals.totalRegistered : 0,
  }
}
