import { z } from 'zod'

/**
 * Client-side reporting validation. Ensures report requests are valid before submission.
 * The backend is the authority on report generation.
 */

export const exportReportSchema = z.object({
  event_id: z.string().min(1, 'Event ID is required.'),
  format: z.enum(['csv', 'pdf', 'json', 'xlsx'], {
    errorMap: () => ({ message: 'Format must be csv, pdf, json, or xlsx.' }),
  }),
  include_timeline: z.boolean().optional(),
  include_statistics: z.boolean().optional(),
  include_participant_details: z.boolean().optional(),
})

export const reportFiltersSchema = z.object({
  event_id: z.string().optional(),
  start_date: z.string().datetime().optional(),
  end_date: z.string().datetime().optional(),
  attendance_outcome: z
    .enum(['verified', 'manual_override', 'rejected', 'no_show', 'pending'])
    .optional(),
  location_verified: z.boolean().optional(),
  photo_verified: z.boolean().optional(),
  search_query: z
    .string()
    .max(100, 'Search query must be 100 characters or less.')
    .optional()
    .or(z.literal('')),
})

export const generateReportSchema = z.object({
  event_id: z.string().min(1, 'Event ID is required.'),
  include_timeline: z.boolean().optional(),
  include_statistics: z.boolean().optional(),
  filters: reportFiltersSchema.optional(),
})

export type ExportReportFormValues = z.infer<typeof exportReportSchema>
export type ReportFiltersFormValues = z.infer<typeof reportFiltersSchema>
export type GenerateReportFormValues = z.infer<typeof generateReportSchema>
