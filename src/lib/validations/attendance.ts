import { z } from 'zod'

/**
 * Client-side attendance validation.
 * Validates location data before submission.
 */

export const locationSchema = z.object({
  latitude: z.number().min(-90).max(90, 'Invalid latitude.'),
  longitude: z.number().min(-180).max(180, 'Invalid longitude.'),
  accuracy_meters: z.number().positive().optional(),
})

export const checkInSchema = z.object({
  session_id: z.string().min(1, 'Session ID is required.'),
  lat: z.number().min(-90).max(90, 'Invalid latitude.'),
  lng: z.number().min(-180).max(180, 'Invalid longitude.'),
  gps_accuracy_meters: z.number().positive().optional(),
})

export type LocationValues = z.infer<typeof locationSchema>
export type CheckInValues = z.infer<typeof checkInSchema>
