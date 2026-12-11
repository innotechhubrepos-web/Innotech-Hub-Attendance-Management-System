/**
 * Client-side search for report tables.
 *
 * The `/reports/volunteers` and `/reports/events` endpoints return whole arrays
 * with no query support, so searching and paging happen here. Kept pure so the
 * behaviour is unit-tested and identical across the two tables.
 */

import type { EventReportItem, VolunteerReportItem } from '@/types/reporting'

export function filterVolunteerRows(
  rows: readonly VolunteerReportItem[],
  search: string,
): VolunteerReportItem[] {
  const term = search.trim().toLowerCase()
  if (!term) return [...rows]
  return rows.filter((row) => row.name.toLowerCase().includes(term))
}

export function filterEventRows(
  rows: readonly EventReportItem[],
  search: string,
): EventReportItem[] {
  const term = search.trim().toLowerCase()
  if (!term) return [...rows]
  return rows.filter((row) => row.event_name.toLowerCase().includes(term))
}

/**
 * A blocked volunteer is an operational flag worth surfacing distinctly. The
 * backend spells "not blocked" several ways, so normalise before comparing.
 */
export function isVolunteerBlocked(row: Pick<VolunteerReportItem, 'block_status'>): boolean {
  const status = (row.block_status ?? '').trim().toLowerCase()
  return status !== '' && status !== 'none' && status !== 'active' && status !== 'not_blocked'
}
