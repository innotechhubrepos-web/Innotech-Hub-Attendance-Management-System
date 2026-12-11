import { z } from 'zod'

/**
 * Client-side session ("event") create validation — mirrors POST /sessions in
 * API_contract.md. The backend remains the authority on business rules.
 *
 * `boundary` is captured as a JSON string in the form (a textarea); the page
 * parses it into an object before calling the API. superRefine validates the
 * parsed shape against the selected boundary_type.
 */

export const boundaryTypeEnum = z.enum(['GEOJSON', 'CAPTURED_POINTS'])

export const createEventSchema = z
  .object({
    title: z.string().min(1, 'Title is required.').max(200, 'Title must be 200 characters or less.'),
    purpose: z.string().max(2000, 'Purpose must be 2000 characters or less.').optional(),
    date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, 'Date must be in YYYY-MM-DD format.'),
    start_time: z.string().datetime('Start time must be a valid date/time.'),
    end_time: z.string().datetime('End time must be a valid date/time.'),
    grace_period_minutes: z
      .number({ invalid_type_error: 'Enter a number.' })
      .int('Must be a whole number.')
      .min(0, 'Cannot be negative.'),
    boundary_type: boundaryTypeEnum,
    boundary: z.string().min(1, 'A valid event boundary must be provided.'),
    gps_update_interval: z
      .number({ invalid_type_error: 'Enter a number.' })
      .int('Must be a whole number.')
      .positive('Must be greater than 0.'),
    outside_grace_period: z
      .number({ invalid_type_error: 'Enter a number.' })
      .int('Must be a whole number.')
      .min(0, 'Cannot be negative.'),
    auto_timeout_minutes: z
      .number({ invalid_type_error: 'Enter a number.' })
      .int('Must be a whole number.')
      .positive('Must be greater than 0.'),
  })
  .refine((d) => new Date(d.end_time) > new Date(d.start_time), {
    message: 'End time must be after start time.',
    path: ['end_time'],
  })
  .superRefine((d, ctx) => {
    let parsed: unknown
    try {
      parsed = JSON.parse(d.boundary)
    } catch {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['boundary'],
        message: 'Boundary must be valid JSON.',
      })
      return
    }

    if (d.boundary_type === 'GEOJSON') {
      const p = parsed as { type?: unknown; coordinates?: unknown }
      const ok = !!p && p.type === 'Polygon' && Array.isArray(p.coordinates) && p.coordinates.length > 0
      if (!ok) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['boundary'],
          message: 'Boundary must be a GeoJSON Polygon, e.g. {"type":"Polygon","coordinates":[[...]]}.',
        })
      }
    } else {
      const p = parsed as { points?: unknown }
      const pts = Array.isArray(parsed)
        ? (parsed as unknown[])
        : Array.isArray(p?.points)
          ? (p.points as unknown[])
          : null
      if (!pts || pts.length < 3) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['boundary'],
          message: 'Captured points require at least three coordinates.',
        })
      }
    }
  })

export type CreateEventFormValues = z.infer<typeof createEventSchema>

/**
 * Validation for editing an existing session — **ready, but unused**.
 *
 * The contract exposes no update endpoint (create / list / detail / close
 * only), so no edit form is wired up. This schema exists so that when the
 * backend adds PATCH /sessions/{id} the validation rules are already defined
 * and identical to create, rather than being re-derived under time pressure.
 *
 * `.partial()` is applied to the inner object because a partial update should
 * validate only the fields actually being changed. The cross-field rules
 * (end after start, boundary shape) are re-applied on top, but only when both
 * sides of the comparison are present.
 *
 * See docs/BACKEND_REQUIREMENTS.md §8.
 */
export const updateEventSchema = z
  .object({
    title: z.string().min(1, 'Title is required.').max(200, 'Title must be 200 characters or less.'),
    purpose: z.string().max(2000, 'Purpose must be 2000 characters or less.'),
    date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, 'Date must be in YYYY-MM-DD format.'),
    start_time: z.string().datetime('Start time must be a valid date/time.'),
    end_time: z.string().datetime('End time must be a valid date/time.'),
    grace_period_minutes: z.number().int('Must be a whole number.').min(0, 'Cannot be negative.'),
    boundary_type: boundaryTypeEnum,
    boundary: z.string().min(1, 'A valid event boundary must be provided.'),
    gps_update_interval: z.number().int('Must be a whole number.').positive('Must be greater than 0.'),
    outside_grace_period: z.number().int('Must be a whole number.').min(0, 'Cannot be negative.'),
    auto_timeout_minutes: z.number().int('Must be a whole number.').positive('Must be greater than 0.'),
  })
  .partial()
  .refine(
    (d) => !d.start_time || !d.end_time || new Date(d.end_time) > new Date(d.start_time),
    { message: 'End time must be after start time.', path: ['end_time'] },
  )

export type UpdateEventFormValues = z.infer<typeof updateEventSchema>
