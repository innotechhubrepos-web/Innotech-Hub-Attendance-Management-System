import { api } from '@/lib/api'
import { parseResponse } from '@/lib/api-validation/parse-response'
import {
  attendanceHistorySchema,
  checkInResponseSchema,
} from '@/lib/api-validation/schemas/domain'
import type { AttendanceHistoryResponse, CheckInResponse } from '@/types/attendance'
import { logger } from '@/lib/logger'

/**
 * Attendance Photo Upload Response
 */
interface AttendancePhotoUploadResponse {
  photo_reference: string
  upload_id: string
  uploaded_at: string
}

/**
 * Attendance API — per API_contract.md → Attendance / Check-in.
 * - POST /attendance/check-in: multipart (session_id, latitude, longitude, gps_accuracy_meters, photo file)
 * - POST /attendance/photos: upload photo for offline check-in reference (device_id, photo file)
 * - POST /attendance/check-out: end attendance session (attendance_id, latitude, longitude, accuracy, captured_at)
 * - GET  /attendance/history: bare array of history items
 *
 * Emergency leave is handled by the Emergency Tickets module (ticket-service.ts),
 * per the contract — attendance no longer owns an early-checkout flow.
 *
 * Check-in responses are validated: `final_status` and `distance_meters` are
 * the record of whether a volunteer was actually present, so an unexpected
 * shape must surface immediately rather than be rendered as a valid outcome.
 */
export const attendanceService = {
  /**
   * POST /attendance/check-in — multipart form: session_id, latitude, longitude,
   * gps_accuracy_meters, photo file. Returns the created attendance record.
   */
  async checkIn(
    sessionId: string,
    gpsLatitude: number,
    gpsLongitude: number,
    gpsAccuracyMeters: number,
    photoFile: File,
  ): Promise<CheckInResponse> {
    const formData = new FormData()
    formData.append('session_id', sessionId)
    formData.append('latitude', gpsLatitude.toString())
    formData.append('longitude', gpsLongitude.toString())
    formData.append('gps_accuracy_meters', gpsAccuracyMeters.toString())
    formData.append('photo', photoFile)

    const { data } = await api.post<unknown>('/attendance/check-in', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return parseResponse(
      checkInResponseSchema,
      data,
      'POST /attendance/check-in',
    ) as CheckInResponse
  },

  /**
   * POST /attendance/photos — Pre-upload a photo for offline check-in reference.
   * Used for offline synchronization: upload the photo first, get a reference ID,
   * then queue the CHECK_IN operation with that reference.
   *
   * Per Phase 4 offline sync design, photos are uploaded separately so that
   * CHECK_IN operations can reference them by ID during offline sync.
   */
  async uploadPhotoForOfflineCheckIn(
    photoFile: File,
    deviceId: string,
  ): Promise<AttendancePhotoUploadResponse> {
    const formData = new FormData()
    formData.append('photo', photoFile)
    formData.append('device_id', deviceId)

    try {
      const { data } = await api.post<unknown>('/attendance/photos', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })

      return data as AttendancePhotoUploadResponse
    } catch (err) {
      logger.error('Failed to upload attendance photo:', err)
      throw err
    }
  },

  /** GET /attendance/history — the authenticated member's check-ins (bare array). */
  async getAttendanceHistory(): Promise<AttendanceHistoryResponse> {
    const { data } = await api.get<unknown>('/attendance/history')
    return parseResponse(
      attendanceHistorySchema,
      data,
      'GET /attendance/history',
    ) as AttendanceHistoryResponse
  },

  /**
   * GET /attendance/current-session — Get the member's currently active session.
   * Returns session_id and session_title if member is checked in to an open session,
   * otherwise returns null.
   */
  async getCurrentSession(): Promise<{ session_id: string; session_title: string } | null> {
    try {
      const { data } = await api.get<unknown>('/attendance/current-session')
      return data as { session_id: string; session_title: string } | null
    } catch (err) {
      logger.error('Failed to get current session:', err)
      return null
    }
  },

  /**
   * POST /attendance/check-out — End an attendance session.
   * Submits final GPS location and captures the checkout timestamp.
   * 
   * Per Phase 2+: Members can explicitly check out before session timeout.
   * This provides an audit trail for early exits and allows presence monitoring cleanup.
   *
   * @param attendanceId - Attendance record ID (from check-in response)
   * @param latitude - Final GPS latitude
   * @param longitude - Final GPS longitude
   * @param accuracy - GPS accuracy in meters
   * @param capturedAt - ISO 8601 timestamp when location was captured
   * @returns Checkout response with confirmation
   */
  async checkOut(
    attendanceId: string,
    latitude: number,
    longitude: number,
    accuracy: number,
    capturedAt: string,
  ): Promise<{ id: string; check_out_time: string; final_status: string }> {
    const payload = {
      attendance_id: attendanceId,
      latitude,
      longitude,
      accuracy,
      captured_at: capturedAt,
    }

    try {
      const { data } = await api.post<unknown>('/attendance/check-out', payload)
      return data as { id: string; check_out_time: string; final_status: string }
    } catch (err) {
      logger.error('Failed to check out:', err)
      throw err
    }
  },
}
