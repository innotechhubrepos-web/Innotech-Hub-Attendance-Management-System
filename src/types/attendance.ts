/**
 * Attendance types — per API_contract.md → Attendance / Check-in.
 * Statuses use the contract wire format (lowercase). Emergency leave lives in
 * the Emergency Tickets module (types/ticket.ts).
 */

export type AttendanceStatus = 'present' | 'late' | 'pending_verification' | 'rejected'

export type EarlyCheckoutStatus = 'pending' | 'approved' | 'rejected'

/**
 * Success response from POST /attendance/check-in (201) — the created record.
 * Fields exactly per API_contract.md.
 */
export interface CheckInResponse {
  id: string
  session_id: string
  check_in_time: string // ISO 8601, server time
  distance_meters: number // computed server-side (Haversine)
  gps_accuracy_meters: number
  final_status: AttendanceStatus
  flag_reason?: string // e.g. 'GPS_ACCURACY_TOO_LOW' when pending_verification
}

/** The created attendance record referenced by the emergency-ticket flow. */
export type AttendanceRecord = CheckInResponse

/** Single item in GET /attendance/history (contract shape). */
export interface AttendanceHistoryItem {
  session_id: string
  session_title: string
  check_in_time: string
  final_status: AttendanceStatus
}

/** GET /attendance/history — a bare array. */
export type AttendanceHistoryResponse = AttendanceHistoryItem[]

/**
 * Error codes from POST /attendance/check-in (per API_contract.md).
 * GPS_ACCURACY_TOO_LOW is NOT an error — it returns 201 with
 * final_status 'pending_verification' and flag_reason set.
 */
export type CheckInErrorCode =
  | 'OUTSIDE_BOUNDARY'
  | 'SESSION_NOT_OPEN'
  | 'DUPLICATE_CHECK_IN'
  | 'INVALID_PHOTO_TYPE'
  | 'PHOTO_TOO_LARGE'
  | 'DUPLICATE_PHOTO_TOKEN'
