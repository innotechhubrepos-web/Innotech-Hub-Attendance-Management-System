import { isApiError } from '@/lib/api'
import type { CheckInErrorCode } from '@/types/attendance'

/**
 * Translate a normalized ApiError into a user-facing message for auth flows.
 * Prefers the backend's own message where it is meaningful; falls back to a
 * friendly default so raw/internal detail is never shown (rules_frontend.md §5).
 */
export function getAuthErrorMessage(error: unknown): string {
  if (isApiError(error)) {
    switch (error.code) {
      case 'INVALID_CREDENTIALS':
        return 'Incorrect email or password. Please try again.'
      case 'VALIDATION_ERROR':
        return error.message || 'Please check the details you entered.'
      case 'UNAUTHORIZED':
        return 'Your session has expired. Please sign in again.'
      case 'FORBIDDEN':
        // A permission failure, not an authentication failure — telling the
        // user to sign in again would send them round a loop that cannot fix it.
        return 'You do not have permission to perform this action.'
      case 'NETWORK_ERROR':
        return error.message
      default:
        return error.message || 'Something went wrong. Please try again.'
    }
  }
  return 'Something went wrong. Please try again.'
}

/**
 * Translate check-in error codes to user-facing messages.
 * Per API_contract.md — Attendance / Check-in error responses.
 */
export function getCheckInErrorMessage(errorCode: CheckInErrorCode | string): string {
  switch (errorCode) {
    case 'OUTSIDE_BOUNDARY':
      return 'You are outside the venue boundary. Please move closer and try again.'
    case 'SESSION_NOT_OPEN':
      return 'This session is not open for check-in. Please check the date and time.'
    case 'DUPLICATE_CHECK_IN':
      return 'You have already checked in to this session.'
    case 'INVALID_PHOTO_TYPE':
      return 'The photo must be a JPEG or PNG image.'
    case 'PHOTO_TOO_LARGE':
      return 'The photo exceeds the 5MB size limit. Please retake it.'
    case 'DUPLICATE_PHOTO_TOKEN':
      return 'This photo has already been used. Please capture a new one.'
    default:
      return 'Check-in failed. Please try again.'
  }
}

/**
 * Translate Emergency Ticket error codes to user-facing messages.
 * Per API_contract.md → Emergency Tickets error responses.
 */
export function getTicketErrorMessage(errorCode: string): string {
  switch (errorCode) {
    case 'EMERGENCY_TICKET_EXISTS':
      return 'You already have an active emergency request for this session.'
    case 'EMERGENCY_TICKET_NOT_FOUND':
      return 'Emergency request not found. It may have already been resolved.'
    case 'EMERGENCY_ALREADY_PROCESSED':
      return 'This request has already been reviewed and cannot be changed.'
    case 'ATTENDANCE_NOT_ACTIVE':
      return 'You can only request emergency leave during an active session.'
    case 'VOLUNTEER_BLOCKED':
      return 'You are currently blocked from participating.'
    case 'VALIDATION_ERROR':
      return 'Please check the details you entered.'
    default:
      return 'Emergency request failed. Please try again.'
  }
}
