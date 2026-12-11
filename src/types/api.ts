/**
 * Normalized API error used everywhere in the frontend.
 * The backend uses more than one error envelope across the contract; the
 * shared API client (see `lib/api.ts`) flattens all of them into this shape.
 */
export interface ApiError {
  /** Stable machine code, e.g. INVALID_CREDENTIALS, OUTSIDE_BOUNDARY. */
  code: string
  /** Human-readable message safe to surface to the user. */
  message: string
  /** HTTP status (0 for network/unknown failures). */
  status: number
  /** Optional structured details from the backend. */
  details?: unknown
}

/** Some endpoints wrap payloads: `{ success, message, data }`. */
export interface ApiEnvelope<T> {
  success: boolean
  message: string
  data: T
}
