/**
 * Geographic types for corner-based boundary capture
 */

export interface Corner {
  /** Optional unique identifier for React keys */
  id?: string
  /** Latitude in decimal degrees (-90 to 90) */
  lat: number
  /** Longitude in decimal degrees (-180 to 180) */
  lng: number
  /** GPS accuracy in meters (optional) */
  accuracy?: number
  /** Capture timestamp (optional) */
  timestamp?: string
  /** Capture status for UI feedback */
  status?: 'capturing' | 'captured' | 'error'
}

export interface BoundaryCaptureState {
  corners: Corner[]
  method: 'manual' | 'gps'
  isCapturing: boolean
  currentCornerIndex: number | null
}

export type CoordinateValidationResult =
  | { valid: true }
  | { valid: false; error: string }
