/**
 * ✅ PHASE 2 SCOPE — CONTRACT-COMPLIANT TYPES
 *
 * Presence monitoring types for real-time event tracking.
 * All types conform to API_contract.md presence monitoring endpoints.
 * 
 * Contract endpoints:
 *   - POST /presence/location (submit GPS heartbeat)
 *   - GET /presence/{attendanceId} (retrieve presence history)
 *   - GET /presence (list presence events with filters)
 * 
 * Status: All types align with contract specifications
 */

export type PresenceState = 'present' | 'temporarily_absent' | 'left' | 'unknown'
export type TimelineEventType =
  | 'checked_in'
  | 'left_boundary'
  | 'returned_boundary'
  | 'check_out'
  | 'system_message'
  | 'admin_remark'

/**
 * ✅ CONTRACT: Status value from /presence endpoint
 * Actual contract values: CHECK_IN, PRESENCE_OK, LEFT, RETURNED, CHECK_OUT, ACTIVE, OUTSIDE, DISCONNECTED, COMPLETED
 * Frontend maps these to internal PresenceState for UI compatibility
 */
export type PresenceStatus = 'CHECK_IN' | 'PRESENCE_OK' | 'LEFT' | 'RETURNED' | 'CHECK_OUT' | 'ACTIVE' | 'OUTSIDE' | 'DISCONNECTED' | 'COMPLETED'

/**
 * ✅ CONTRACT: Response from POST /presence/location
 */
export interface PresenceEvent {
  id?: string
  attendance_id: string
  status: PresenceStatus
  inside_boundary?: boolean
  captured_at?: string
  latitude?: number
  longitude?: number
  accuracy?: number
  provider?: string
  timestamp?: string
}

/**
 * Real-time participant presence state during an active event.
 * Derived from presence records for dashboard display.
 */
export interface ParticipantPresence {
  user_id: string
  user_name: string
  status: PresenceState
  check_in_time: string // ISO 8601
  last_location_time?: string // ISO 8601
  last_known_status?: PresenceState
  duration_seconds?: number
  is_verified: boolean
  warning_level?: 'none' | 'away_warning' | 'extended_absence'
  remark?: string
}

/**
 * Timeline event for presence changes during an event.
 */
export interface TimelineEvent {
  id: string
  event_type: TimelineEventType
  user_id: string
  user_name?: string
  timestamp: string // ISO 8601
  message: string
  details?: Record<string, unknown>
  duration_seconds?: number
}

/**
 * ✅ DERIVED FROM CONTRACT
 * Monitoring state for an active event (aggregated from presence records).
 * Frontend aggregates individual /presence responses into this format.
 */
export interface EventMonitoring {
  event_id: string
  event_name: string
  status: 'active' | 'completed' | 'paused'
  start_time: string // ISO 8601
  current_time: string // ISO 8601
  elapsed_seconds: number
  expected_duration_seconds?: number
  total_participants: number
  present_count: number
  absent_count: number
  awaiting_action_count: number
  completed_count: number
  monitoring_alerts?: string[]
  last_sync_time: string // ISO 8601
}

/**
 * ✅ DERIVED FROM CONTRACT
 * Monitoring summary for dashboard display.
 * Frontend groups individual presence records by status.
 */
export interface MonitoringSummary {
  present: ParticipantPresence[]
  temporarily_absent: ParticipantPresence[]
  awaiting_action: ParticipantPresence[]
  completed: ParticipantPresence[]
}

/**
 * ✅ CONTRACT: Response from GET /presence/{attendanceId}
 * Presence history with timeline for one attendance record.
 */
export interface PresenceHistory {
  participant: ParticipantPresence
  timeline: TimelineEvent[]
  current_state: PresenceState
  total_present_duration_seconds: number
  last_update_time: string // ISO 8601
}
