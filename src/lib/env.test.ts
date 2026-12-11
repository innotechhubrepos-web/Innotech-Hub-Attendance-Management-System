import { describe, it, expect } from 'vitest'
import { validateEnv, EnvValidationError, isLocalhostUrl } from './env'

describe('validateEnv', () => {
  describe('development', () => {
    it('falls back to the localhost default when unset', () => {
      const env = validateEnv({ MODE: 'development' })
      expect(env.apiBaseUrl).toBe('http://localhost:8000')
      expect(env.isDev).toBe(true)
      expect(env.isProd).toBe(false)
    })

    it('accepts an explicit localhost URL', () => {
      const env = validateEnv({ MODE: 'development', VITE_API_BASE_URL: 'http://localhost:9000' })
      expect(env.apiBaseUrl).toBe('http://localhost:9000')
    })

    it('strips trailing slashes', () => {
      const env = validateEnv({ MODE: 'development', VITE_API_BASE_URL: 'http://localhost:8000///' })
      expect(env.apiBaseUrl).toBe('http://localhost:8000')
    })

    it('rejects a non-absolute URL even in development', () => {
      expect(() => validateEnv({ MODE: 'development', VITE_API_BASE_URL: '/api' })).toThrow(
        EnvValidationError,
      )
    })
  })

  describe('production', () => {
    it('accepts a https non-localhost URL', () => {
      const env = validateEnv({ MODE: 'production', VITE_API_BASE_URL: 'https://api.example.org' })
      expect(env.apiBaseUrl).toBe('https://api.example.org')
      expect(env.isProd).toBe(true)
    })

    it('THROWS when the variable is missing (no silent localhost fallback)', () => {
      expect(() => validateEnv({ MODE: 'production' })).toThrow(EnvValidationError)
      expect(() => validateEnv({ MODE: 'production' })).toThrow(/required for production/i)
    })

    it('THROWS when pointed at localhost', () => {
      expect(() =>
        validateEnv({ MODE: 'production', VITE_API_BASE_URL: 'http://localhost:8000' }),
      ).toThrow(/localhost/i)
    })

    it('THROWS when pointed at 127.0.0.1', () => {
      expect(() =>
        validateEnv({ MODE: 'production', VITE_API_BASE_URL: 'http://127.0.0.1:8000' }),
      ).toThrow(/localhost/i)
    })

    it('THROWS on plaintext http (mixed content)', () => {
      expect(() =>
        validateEnv({ MODE: 'production', VITE_API_BASE_URL: 'http://api.example.org' }),
      ).toThrow(/https/i)
    })

    it('reports every problem at once', () => {
      try {
        validateEnv({ MODE: 'production', VITE_API_BASE_URL: 'http://localhost:8000' })
        expect.unreachable('should have thrown')
      } catch (error) {
        expect(error).toBeInstanceOf(EnvValidationError)
        // localhost AND non-https are both reported.
        expect((error as EnvValidationError).issues.length).toBe(2)
      }
    })
  })

  describe('test mode', () => {
    it('is permissive like development', () => {
      const env = validateEnv({ MODE: 'test' })
      expect(env.isTest).toBe(true)
      expect(env.apiBaseUrl).toBe('http://localhost:8000')
    })
  })
})

describe('isLocalhostUrl', () => {
  it.each([
    ['http://localhost:8000', true],
    ['http://127.0.0.1', true],
    ['https://api.example.org', false],
    ['not-a-url', false],
  ])('%s → %s', (url, expected) => {
    expect(isLocalhostUrl(url)).toBe(expected)
  })
})
