import { describe, it, expect, vi, beforeEach } from 'vitest'
import { z } from 'zod'
import {
  parseResponse,
  parseResponseSafe,
  ResponseValidationError,
  isResponseValidationError,
} from './parse-response'
import { loginResponseSchema, userSchema } from './schemas/auth'

vi.mock('@/lib/logger', () => ({
  logger: { error: vi.fn(), warn: vi.fn(), info: vi.fn(), debug: vi.fn() },
}))

const schema = z.object({ id: z.string(), count: z.number() })

describe('parseResponse', () => {
  beforeEach(() => vi.clearAllMocks())

  it('returns the parsed value when the payload matches', () => {
    expect(parseResponse(schema, { id: 'a', count: 1 }, 'GET /x')).toEqual({
      id: 'a',
      count: 1,
    })
  })

  it('throws when a required field is missing', () => {
    expect(() => parseResponse(schema, { id: 'a' }, 'GET /x')).toThrow(ResponseValidationError)
  })

  it('throws when a field has the wrong type', () => {
    // The classic silent failure: a number arrives as a string and every
    // downstream arithmetic quietly produces garbage.
    expect(() => parseResponse(schema, { id: 'a', count: '12' }, 'GET /x')).toThrow(
      ResponseValidationError,
    )
  })

  it('throws on null / undefined payloads', () => {
    expect(() => parseResponse(schema, null, 'GET /x')).toThrow(ResponseValidationError)
    expect(() => parseResponse(schema, undefined, 'GET /x')).toThrow(ResponseValidationError)
  })

  it('carries the request context and structured field paths', () => {
    try {
      parseResponse(schema, { id: 1, count: 'x' }, 'GET /widgets')
      expect.unreachable('should have thrown')
    } catch (error) {
      expect(isResponseValidationError(error)).toBe(true)
      const err = error as ResponseValidationError
      expect(err.context).toBe('GET /widgets')
      expect(err.code).toBe('INVALID_RESPONSE')
      expect(err.details).toEqual([
        expect.objectContaining({ path: 'id' }),
        expect.objectContaining({ path: 'count' }),
      ])
    }
  })

  it('does not log the raw payload (it may contain PII)', async () => {
    const { logger } = await import('@/lib/logger')
    const secretPayload = { id: 1, count: 'x', email: 'user@example.com' }
    expect(() => parseResponse(schema, secretPayload, 'GET /x')).toThrow()

    const logged = JSON.stringify(vi.mocked(logger.error).mock.calls)
    expect(logged).not.toContain('user@example.com')
  })
})

describe('parseResponseSafe', () => {
  beforeEach(() => vi.clearAllMocks())

  it('returns the parsed value on success', () => {
    expect(parseResponseSafe(schema, { id: 'a', count: 1 }, 'GET /x', { id: '', count: 0 })).toEqual(
      { id: 'a', count: 1 },
    )
  })

  it('returns the fallback instead of throwing on failure', () => {
    const fallback = { id: '', count: 0 }
    expect(parseResponseSafe(schema, { broken: true }, 'GET /x', fallback)).toBe(fallback)
  })

  it('warns so a degraded response is still visible in logs', async () => {
    const { logger } = await import('@/lib/logger')
    parseResponseSafe(schema, {}, 'GET /x', { id: '', count: 0 })
    expect(logger.warn).toHaveBeenCalled()
  })
})

describe('auth schemas', () => {
  it('normalizes an uppercase role to lowercase', () => {
    // The DB stores uppercase while the contract examples show lowercase;
    // casing drift must never strip a user's access.
    const user = parseResponse(
      userSchema,
      { id: '1', full_name: 'A', email: 'a@b.c', role: 'ADMIN' },
      'GET /me',
    )
    expect(user.role).toBe('admin')
  })

  it('accepts an already-lowercase role', () => {
    const user = parseResponse(
      userSchema,
      { id: '1', full_name: 'A', email: 'a@b.c', role: 'member' },
      'GET /me',
    )
    expect(user.role).toBe('member')
  })

  it('REJECTS an unknown role rather than guessing', () => {
    // Inventing a default here would be an authorization decision made by a
    // typo. Fail loudly instead.
    expect(() =>
      parseResponse(
        userSchema,
        { id: '1', full_name: 'A', email: 'a@b.c', role: 'superuser' },
        'GET /me',
      ),
    ).toThrow(ResponseValidationError)
  })

  it('rejects a login response with an empty access_token', () => {
    expect(() =>
      parseResponse(
        loginResponseSchema,
        {
          access_token: '',
          token_type: 'bearer',
          expires_in_minutes: 60,
          user: { id: '1', full_name: 'A', email: 'a@b.c', role: 'admin' },
        },
        'POST /auth/login',
      ),
    ).toThrow(ResponseValidationError)
  })

  it('accepts a valid login response', () => {
    const parsed = parseResponse(
      loginResponseSchema,
      {
        access_token: 'tok',
        token_type: 'bearer',
        expires_in_minutes: 60,
        user: { id: '1', full_name: 'A', email: 'a@b.c', role: 'ADMIN' },
      },
      'POST /auth/login',
    )
    expect(parsed.access_token).toBe('tok')
    expect(parsed.user.role).toBe('admin')
  })
})
