/**
 * Runtime contracts for the Authentication endpoints (API_contract.md → Auth).
 *
 * These mirror `src/types/auth.ts`, but unlike the TypeScript types they are
 * enforced at runtime. `role` in particular decides which routes a user can
 * reach, so it is validated strictly rather than trusted.
 */

import { z } from 'zod'

/**
 * The contract's examples return lowercase roles while the DB stores uppercase.
 * We accept either and normalize to lowercase, so casing drift on the backend
 * can never silently strip a user's access.
 */
export const userRoleSchema = z
  .string()
  .transform((value) => value.toLowerCase())
  .pipe(z.enum(['admin', 'member']))

export const userSchema = z.object({
  id: z.string().min(1),
  full_name: z.string(),
  email: z.string(),
  role: userRoleSchema,
})

export const loginResponseSchema = z.object({
  access_token: z.string().min(1, 'access_token must not be empty'),
  token_type: z.string(),
  expires_in_minutes: z.number(),
  user: userSchema,
})

export type ValidatedUser = z.infer<typeof userSchema>
export type ValidatedLoginResponse = z.infer<typeof loginResponseSchema>
