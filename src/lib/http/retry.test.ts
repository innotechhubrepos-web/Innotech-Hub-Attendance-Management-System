import { describe, it, expect } from 'vitest'
import {
  shouldRetry,
  computeBackoffMs,
  parseRetryAfterMs,
  DEFAULT_RETRY_POLICY,
} from './retry'

const policy = DEFAULT_RETRY_POLICY

describe('shouldRetry', () => {
  it('retries idempotent methods on a transport failure (no response)', () => {
    expect(shouldRetry({ method: 'get', status: 0, attempt: 0, policy })).toBe(true)
    expect(shouldRetry({ method: 'get', status: undefined, attempt: 0, policy })).toBe(true)
  })

  it.each([408, 429, 500, 502, 503, 504])('retries status %i', (status) => {
    expect(shouldRetry({ method: 'get', status, attempt: 0, policy })).toBe(true)
  })

  it.each([400, 401, 403, 404, 409, 422])('does NOT retry client error %i', (status) => {
    expect(shouldRetry({ method: 'get', status, attempt: 0, policy })).toBe(false)
  })

  it('does NOT retry non-idempotent writes by default', () => {
    // Repeating a POST could duplicate a check-in or a submission.
    expect(shouldRetry({ method: 'post', status: 503, attempt: 0, policy })).toBe(false)
    expect(shouldRetry({ method: 'patch', status: 503, attempt: 0, policy })).toBe(false)
  })

  it('retries a POST when the caller explicitly opts in', () => {
    const optIn = { ...policy, methods: new Set(['post']) }
    expect(shouldRetry({ method: 'post', status: 503, attempt: 0, policy: optIn })).toBe(true)
  })

  it('stops once the attempt budget is exhausted', () => {
    expect(shouldRetry({ method: 'get', status: 500, attempt: policy.maxRetries, policy })).toBe(
      false,
    )
  })

  it('never retries a cancelled request', () => {
    expect(shouldRetry({ method: 'get', status: 0, attempt: 0, policy, canceled: true })).toBe(
      false,
    )
  })

  it('treats method casing consistently', () => {
    expect(shouldRetry({ method: 'GET', status: 500, attempt: 0, policy })).toBe(true)
  })
})

describe('computeBackoffMs', () => {
  it('grows exponentially with the attempt number', () => {
    const noJitter = () => 1
    expect(computeBackoffMs(0, policy, noJitter)).toBe(policy.baseDelayMs)
    expect(computeBackoffMs(1, policy, noJitter)).toBe(policy.baseDelayMs * 2)
    expect(computeBackoffMs(2, policy, noJitter)).toBe(policy.baseDelayMs * 4)
  })

  it('never exceeds maxDelayMs', () => {
    expect(computeBackoffMs(20, policy, () => 1)).toBe(policy.maxDelayMs)
  })

  it('applies jitter so clients do not retry in lockstep', () => {
    expect(computeBackoffMs(3, policy, () => 0)).toBe(0)
    expect(computeBackoffMs(3, policy, () => 1)).toBeGreaterThan(0)
  })
})

describe('parseRetryAfterMs', () => {
  it('parses delay-seconds', () => {
    expect(parseRetryAfterMs('2')).toBe(2000)
    expect(parseRetryAfterMs('0')).toBe(0)
  })

  it('parses an HTTP-date', () => {
    const now = Date.parse('2026-08-01T00:00:00Z')
    expect(parseRetryAfterMs('Sat, 01 Aug 2026 00:00:05 GMT', now)).toBe(5000)
  })

  it('clamps a past date to zero', () => {
    const now = Date.parse('2026-08-01T00:00:10Z')
    expect(parseRetryAfterMs('Sat, 01 Aug 2026 00:00:00 GMT', now)).toBe(0)
  })

  it('returns null when absent or unparseable', () => {
    expect(parseRetryAfterMs(undefined)).toBeNull()
    expect(parseRetryAfterMs('soon-ish')).toBeNull()
  })
})
