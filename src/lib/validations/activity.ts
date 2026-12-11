import { z } from 'zod'

/**
 * Client-side activity validation. Ensures form data is valid before submission.
 * The backend remains the authority on business rules.
 */

export const createActivitySchema = z
  .object({
    event_id: z.string().min(1, 'Event ID is required.'),
    title: z.string().min(1, 'Activity title is required.').max(200, 'Title must be 200 characters or less.'),
    description: z
      .string()
      .min(1, 'Activity description is required.')
      .max(2000, 'Description must be 2000 characters or less.'),
    instructions: z
      .string()
      .max(5000, 'Instructions must be 5000 characters or less.')
      .optional()
      .or(z.literal('')),
    priority: z.enum(['low', 'medium', 'high'], {
      errorMap: () => ({ message: 'Priority must be low, medium, or high.' }),
    }),
    due_date: z.string().datetime('Due date must be a valid date/time.'),
    requires_submission: z.boolean(),
    allowed_attachment_types: z
      .array(z.string())
      .optional(),
    max_attachment_size_mb: z
      .number()
      .min(1, 'Max attachment size must be at least 1 MB.')
      .max(100, 'Max attachment size cannot exceed 100 MB.')
      .optional(),
  })

export const updateActivitySchema = z
  .object({
    title: z
      .string()
      .min(1, 'Activity title is required.')
      .max(200)
      .optional(),
    description: z
      .string()
      .min(1, 'Activity description is required.')
      .max(2000)
      .optional(),
    instructions: z
      .string()
      .max(5000)
      .optional()
      .or(z.literal('')),
    priority: z
      .enum(['low', 'medium', 'high'])
      .optional(),
    due_date: z
      .string()
      .datetime()
      .optional(),
    requires_submission: z.boolean().optional(),
    allowed_attachment_types: z
      .array(z.string())
      .optional(),
    max_attachment_size_mb: z
      .number()
      .min(1)
      .max(100)
      .optional(),
  })

export const submitActivitySchema = z.object({
  activity_id: z.string().min(1, 'Activity ID is required.'),
  event_id: z.string().min(1, 'Event ID is required.'),
  notes: z
    .string()
    .max(2000, 'Notes must be 2000 characters or less.')
    .optional()
    .or(z.literal('')),
  attachment_base64s: z
    .array(
      z.object({
        file_name: z.string().min(1),
        content: z.string(),
        mime_type: z.string(),
      }),
    )
    .optional(),
})

export const approveSubmissionSchema = z.object({
  submission_id: z.string().min(1, 'Submission ID is required.'),
  admin_remarks: z
    .string()
    .max(1000, 'Remarks must be 1000 characters or less.')
    .optional()
    .or(z.literal('')),
})

export const rejectSubmissionSchema = z.object({
  submission_id: z.string().min(1, 'Submission ID is required.'),
  feedback: z
    .string()
    .min(1, 'Feedback is required.')
    .max(2000, 'Feedback must be 2000 characters or less.'),
  allow_resubmission: z.boolean().optional(),
  resubmission_deadline: z
    .string()
    .datetime()
    .optional(),
})

export type CreateActivityFormValues = z.infer<typeof createActivitySchema>
export type UpdateActivityFormValues = z.infer<typeof updateActivitySchema>
export type SubmitActivityFormValues = z.infer<typeof submitActivitySchema>
export type ApproveSubmissionFormValues = z.infer<typeof approveSubmissionSchema>
export type RejectSubmissionFormValues = z.infer<typeof rejectSubmissionSchema>
