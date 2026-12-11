import { z } from 'zod'

/**
 * Client-side login validation. Mirrors the API contract's required fields;
 * the backend remains the authority on credentials (rules_frontend.md §4).
 */
export const loginSchema = z.object({
  email: z.string().min(1, 'Email is required.').email('Enter a valid email address.'),
  password: z.string().min(1, 'Password is required.'),
})

export type LoginFormValues = z.infer<typeof loginSchema>
