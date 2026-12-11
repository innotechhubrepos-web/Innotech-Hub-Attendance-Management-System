/**
 * Runtime validation of API responses.
 *
 * TypeScript types are erased at build time: `api.get<User>(...)` is a promise
 * about the server's behaviour, not a check of it. If the backend renames a
 * field, returns null, or ships a breaking change, the app happily proceeds
 * with a malformed object and fails somewhere far from the cause — or, worse,
 * treats a missing `role` as an authorization outcome.
 *
 * Parsing at the boundary converts "mystery shape from the network" into a
 * value the rest of the app can actually rely on, and turns a contract
 * violation into one clear, reportable error at the point of entry.
 */

import { z } from 'zod'
import { logger } from '@/lib/logger'
import type { ApiError } from '@/types/api'

/** Raised when a response does not match the agreed contract. */
export class ResponseValidationError extends Error implements ApiError {
  readonly code = 'INVALID_RESPONSE'
  readonly status = 0
  readonly details: unknown
  /** Where the failure happened, e.g. "GET /me". */
  readonly context: string

  constructor(context: string, issues: z.ZodIssue[]) {
    super(
      `The server returned an unexpected response for ${context}. ` +
        'This usually means the app and the API are out of sync.',
    )
    this.name = 'ResponseValidationError'
    this.context = context
    this.details = issues.map((issue) => ({
      path: issue.path.join('.') || '(root)',
      message: issue.message,
    }))
  }
}

/**
 * Validate `data` against `schema`.
 *
 * @param schema  Contract the response must satisfy.
 * @param data    Raw value received from the network.
 * @param context Human-readable request label used in errors/logs.
 * @throws {ResponseValidationError} when the payload violates the contract.
 */
export function parseResponse<S extends z.ZodTypeAny>(
  schema: S,
  data: unknown,
  context: string,
): z.infer<S> {
  const result = schema.safeParse(data)

  if (!result.success) {
    // Log the structured issues (never the raw payload — it may hold PII).
    logger.error(
      `Response validation failed for ${context}:`,
      result.error.issues.map((i) => `${i.path.join('.') || '(root)'}: ${i.message}`),
    )
    throw new ResponseValidationError(context, result.error.issues)
  }

  return result.data
}

/**
 * Lenient variant for non-critical, presentational data.
 *
 * Returns `fallback` instead of throwing when validation fails. Use this only
 * where a partially-broken response should degrade the UI rather than block it
 * (e.g. a notification list). Never use it for anything that informs an
 * authorization or correctness decision.
 */
export function parseResponseSafe<S extends z.ZodTypeAny>(
  schema: S,
  data: unknown,
  context: string,
  fallback: z.infer<S>,
): z.infer<S> {
  const result = schema.safeParse(data)
  if (!result.success) {
    logger.warn(
      `Response validation failed for ${context}; using fallback.`,
      result.error.issues.map((i) => `${i.path.join('.') || '(root)'}: ${i.message}`),
    )
    return fallback
  }
  return result.data
}

/** True when a thrown value is a response-contract violation. */
export function isResponseValidationError(
  value: unknown,
): value is ResponseValidationError {
  return value instanceof ResponseValidationError
}
