/**
 * Pure helpers for the session detail view.
 *
 * Kept out of the components so they can be unit-tested and so the component
 * files export components only (which keeps React Fast Refresh working).
 */

import { calculatePolygonArea, geoJSONToCorners } from '@/lib/geo-utils'
import { logger } from '@/lib/logger'
import type { AttendanceFinalStatus, EventBoundary, EventDetail, GeoJSONPolygon } from '@/types/event'
import type { Corner } from '@/types/geo'

/* ── Boundary ───────────────────────────────────────────────────────────── */

/**
 * Best-effort conversion of a stored boundary into corner points.
 *
 * The contract allows two boundary shapes (GEOJSON and CAPTURED_POINTS) and
 * types the value permissively, so this accepts a GeoJSON Polygon, a bare
 * coordinate array, or `{ points: [...] }`. Anything unrecognised yields an
 * empty list rather than throwing — a boundary we cannot draw must not take
 * down the whole detail page.
 */
export function extractCorners(boundary: EventBoundary | undefined): Corner[] {
  if (!boundary) return []

  try {
    const candidate = boundary as Partial<GeoJSONPolygon>
    if (candidate.type === 'Polygon' && Array.isArray(candidate.coordinates)) {
      return geoJSONToCorners(boundary as GeoJSONPolygon)
    }

    const points = Array.isArray(boundary)
      ? boundary
      : ((boundary as { points?: unknown }).points ?? null)

    if (Array.isArray(points)) {
      return points
        .map((point): Corner | null => {
          if (Array.isArray(point) && point.length >= 2) {
            // GeoJSON convention is [lng, lat].
            const lng = Number(point[0])
            const lat = Number(point[1])
            return Number.isFinite(lat) && Number.isFinite(lng) ? { lat, lng } : null
          }
          const record = point as {
            lat?: unknown
            lng?: unknown
            latitude?: unknown
            longitude?: unknown
          }
          const lat = Number(record?.lat ?? record?.latitude)
          const lng = Number(record?.lng ?? record?.longitude)
          return Number.isFinite(lat) && Number.isFinite(lng) ? { lat, lng } : null
        })
        .filter((corner): corner is Corner => corner !== null)
    }
  } catch (error) {
    logger.warn('Could not interpret event boundary for preview:', error)
  }

  return []
}

export interface BoundaryMetadata {
  corners: Corner[]
  cornerCount: number
  areaSquareMeters: number
  canRender: boolean
}

export function describeBoundary(boundary: EventBoundary | undefined): BoundaryMetadata {
  const corners = extractCorners(boundary)
  const canRender = corners.length >= 3
  return {
    corners,
    cornerCount: corners.length,
    areaSquareMeters: canRender ? calculatePolygonArea(corners) : 0,
    canRender,
  }
}

/* ── Attendance summary ─────────────────────────────────────────────────── */

export interface AttendanceCounts {
  total: number
  present: number
  late: number
  pending_verification: number
  rejected: number
}

export function summariseAttendance(event: EventDetail): AttendanceCounts {
  const records = event.attendance_records ?? []
  const counts: AttendanceCounts = {
    total: records.length,
    present: 0,
    late: 0,
    pending_verification: 0,
    rejected: 0,
  }
  for (const record of records) {
    // Guard against a status outside the known union rather than creating a
    // NaN bucket if the backend adds one.
    if (record.final_status in counts) {
      counts[record.final_status as AttendanceFinalStatus] += 1
    }
  }
  return counts
}

/* ── Timeline ───────────────────────────────────────────────────────────── */

export type TimelineEntryKind = 'created' | 'start' | 'end' | 'check-in'

export interface TimelineEntry {
  id: string
  at: string
  title: string
  detail?: string
  kind: TimelineEntryKind
  tone: 'default' | 'success' | 'muted'
}

/**
 * Build a chronological timeline from what GET /sessions/{id} actually returns:
 * the schedule, the creation stamp, and the embedded check-ins.
 *
 * Nothing is inferred beyond ordering. An "event ended" entry, for instance,
 * would assert something the backend never confirmed — the scheduled end time
 * is labelled as scheduled precisely because it may not have happened.
 */
export function buildEventTimeline(event: EventDetail): TimelineEntry[] {
  const entries: TimelineEntry[] = []

  if (event.created_at) {
    entries.push({
      id: 'created',
      at: event.created_at,
      title: 'Session created',
      kind: 'created',
      tone: 'muted',
    })
  }

  if (event.start_time) {
    entries.push({
      id: 'scheduled-start',
      at: event.start_time,
      title: 'Scheduled start',
      kind: 'start',
      tone: 'default',
    })
  }

  for (const record of event.attendance_records ?? []) {
    entries.push({
      id: `checkin-${record.id}`,
      at: record.check_in_time,
      title: `${record.member_name} checked in`,
      detail: `${Math.round(record.distance_meters)} m away · ${record.final_status.replace(/_/g, ' ')}`,
      kind: 'check-in',
      tone: record.final_status === 'rejected' ? 'muted' : 'success',
    })
  }

  if (event.end_time) {
    entries.push({
      id: 'scheduled-end',
      at: event.end_time,
      title: 'Scheduled end',
      kind: 'end',
      tone: 'default',
    })
  }

  return entries.sort((a, b) => new Date(a.at).getTime() - new Date(b.at).getTime())
}
