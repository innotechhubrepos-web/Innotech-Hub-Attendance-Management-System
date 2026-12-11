/**
 * Retry policy for the shared HTTP client.
 *
 * Deliberately conservative: a retry that repeats a non-idempotent write can
 * duplicate real-world side effects (a second check-in, a second submission).
 * We therefore retry only:
 *   • transport failures (no response reached us at all), and
 *   • responses that explicitly indicate "try again" (429 / 5xx),
 * and only for methods that are idempotent by HTTP semantics.
 *
 * A caller that knows its POST is safe to repeat can opt in per request with
 * `{ retry: { methods: ['post'] } }`.
 */

/** Methods that RFC 9110 defines as idempotent — safe to repeat. */
const IDEMPOTENT_METHODS = new Set(['get', 'head', 'options', 'put', 'delete'])

/** Status codes worth retrying. 5xx = server-side; 429 = explicit backpressure. */
const RETRYABLE_STATUSES = new Set([408, 429, 500, 502, 503, 504])

export interface RetryPolicy {
  /** Maximum retry attempts after the initial try. */
  maxRetries: number
  /** Base delay in ms; grows exponentially per attempt. */
  baseDelayMs: number
  /** Upper bound on any single delay. */
  maxDelayMs: number
  /** Methods eligible for retry (lowercase). */
  methods: Set<string>
}

export const DEFAULT_RETRY_POLICY: RetryPolicy = {
  maxRetries: 2,
  baseDelayMs: 300,
  maxDelayMs: 4_000,
  methods: IDEMPOTENT_METHODS,
}

export interface RetryDecisionInput {
  method: string | undefined
  /** HTTP status, or 0/undefined when no response arrived. */
  status: number | undefined
  attempt: number
  policy: RetryPolicy
  /** True when the request was deliberately cancelled — never retry those. */
  canceled?: boolean
}

/**
 * Decide whether a failed request should be retried.
 * Pure and exported so the policy is directly testable.
 */
export function shouldRetry({
  method,
  status,
  attempt,
  policy,
  canceled,
}: RetryDecisionInput): boolean {
  // A cancellation is an intentional caller decision, not a failure to recover.
  if (canceled) return false
  if (attempt >= policy.maxRetries) return false

  const normalizedMethod = (method ?? 'get').toLowerCase()
  if (!policy.methods.has(normalizedMethod)) return false

  // No response at all (DNS failure, connection reset, timeout) → transport
  // problem, and repeating an idempotent request is safe.
  if (status === undefined || status === 0) return true

  return RETRYABLE_STATUSES.has(status)
}

/**
 * Exponential backoff with full jitter.
 *
 * Jitter matters: without it, every client that failed during an outage retries
 * in lockstep and stampedes the server the moment it recovers.
 */
export function computeBackoffMs(
  attempt: number,
  policy: RetryPolicy,
  random: () => number = Math.random,
): number {
  const exponential = policy.baseDelayMs * 2 ** attempt
  const capped = Math.min(exponential, policy.maxDelayMs)
  return Math.round(random() * capped)
}

/**
 * Honour a server-supplied `Retry-After` header when present.
 * Supports both the delay-seconds and HTTP-date forms.
 * Returns null when absent or unparseable.
 */
export function parseRetryAfterMs(
  headerValue: string | undefined,
  now: number = Date.now(),
): number | null {
  if (!headerValue) return null

  const seconds = Number(headerValue)
  if (Number.isFinite(seconds) && seconds >= 0) {
    return seconds * 1000
  }

  const dateMs = Date.parse(headerValue)
  if (Number.isFinite(dateMs)) {
    return Math.max(0, dateMs - now)
  }

  return null
}

export function delay(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(new Error('Aborted'))
      return
    }
    const timer = setTimeout(() => {
      signal?.removeEventListener('abort', onAbort)
      resolve()
    }, ms)
    function onAbort() {
      clearTimeout(timer)
      reject(new Error('Aborted'))
    }
    signal?.addEventListener('abort', onAbort, { once: true })
  })
}
