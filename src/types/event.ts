/**
 * Event (a.k.a. "session") types — mirror API_contract.md → Events.
 * NOTE: the contract's endpoint paths are `/sessions` even though the domain
 * term is "event"; see event-service.ts. Enums use the contract's wire format
 * (lowercase status), not the DB schema's uppercase.
 */

export type EventStatus = 'scheduled' | 'open' | 'closed'

export type BoundaryType = 'GEOJSON' | 'CAPTURED_POINTS'

export type AttendanceFinalStatus = 'present' | 'late' | 'pending_verification' | 'rejected'

/** GeoJSON Polygon, used when boundary_type = GEOJSON. */
export interface GeoJSONPolygon {
  type: 'Polygon'
  coordinates: number[][][]
}

/**
 * Stored event boundary. For GEOJSON this is a GeoJSON Polygon; for
 * CAPTURED_POINTS the backend generates a polygon from captured points.
 * Kept permissive on the client — the backend is authoritative.
 */
export type EventBoundary = GeoJSONPolygon | Record<string, unknown>

/** List item returned by GET /sessions (a subset of the full event). */
export interface EventSummary {
  id: string
  title: string
  status: EventStatus
  date?: string
  start_time: string // ISO 8601
  end_time: string // ISO 8601
}

/** Full event configuration (POST /sessions response; base of the detail view). 
 * 
 * Note: The request uses `boundary`, but the response always returns `geojson`
 * (the normalized storage format) and optionally `captured_points` (when 
 * boundary_type was CAPTURED_POINTS).
 */
export interface Event extends EventSummary {
  purpose?: string
  date: string
  grace_period_minutes: number
  boundary_type: BoundaryType
  geojson: EventBoundary // Backend always returns geojson (normalized)
  captured_points?: unknown // Backend returns captured_points when boundary_type was CAPTURED_POINTS
  gps_update_interval: number
  outside_grace_period: number
  auto_timeout_minutes: number
  created_by: string
  created_at: string
}

/** A check-in embedded in the session detail (GET /sessions/{id}). */
export interface SessionCheckIn {
  id: string
  member_id: string
  member_name: string
  check_in_time: string
  distance_meters: number
  gps_accuracy_meters: number
  final_status: AttendanceFinalStatus
}

/**
 * GET /sessions/{id} — full config plus every check-in so far (admin only).
 * The contract's detail example omits created_by/created_at (they appear only
 * on the POST /sessions response), so they are optional here.
 */
export interface EventDetail extends Omit<Event, 'created_by' | 'created_at'> {
  created_by?: string
  created_at?: string
  attendance_records: SessionCheckIn[]
}

/** POST /sessions request body. */
export interface CreateEventRequest {
  title: string
  purpose?: string
  date: string
  start_time: string
  end_time: string
  grace_period_minutes: number
  boundary_type: BoundaryType
  boundary: EventBoundary
  gps_update_interval: number
  outside_grace_period: number
  auto_timeout_minutes: number
}

/**
 * PATCH /sessions/{id} request body — **NOT YET SUPPORTED BY THE BACKEND**.
 *
 * API_contract.md defines only create / list / detail / close for sessions,
 * so there is no way to edit one today. This type is the frontend half of the
 * contract we would need: every field optional, so a partial update sends only
 * what changed. See docs/BACKEND_REQUIREMENTS.md §8.
 *
 * Nothing in the app calls this yet — wiring UI to a non-existent endpoint
 * would produce a form that silently fails.
 */
export interface UpdateEventRequest {
  title?: string
  purpose?: string
  date?: string
  start_time?: string
  end_time?: string
  grace_period_minutes?: number
  boundary_type?: BoundaryType
  boundary?: EventBoundary
  gps_update_interval?: number
  outside_grace_period?: number
  auto_timeout_minutes?: number
}

/** GET /sessions returns a bare array — no pagination envelope. */
export type EventListResponse = EventSummary[]

/** PATCH /sessions/{id}/close response. */
export interface CloseEventResponse {
  id: string
  status: EventStatus
}
