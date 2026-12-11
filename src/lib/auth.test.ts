import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { loginSchema } from '@/lib/validations/auth'
import { tokenStorage } from '@/utils/storage'

// Test file - mock functions necessarily use any types
/* eslint-disable @typescript-eslint/no-explicit-any */

describe('Authentication Integration Tests', () => {
  describe('Validation Schema', () => {
    it('should require email field', () => {
      const result = loginSchema.safeParse({ email: '', password: 'password123' })
      expect(result.success).toBe(false)
      if (!result.success) {
        const emailError = result.error.errors.find((e) => e.path[0] === 'email')
        expect(emailError?.message).toBe('Email is required.')
      }
    })

    it('should validate email format', () => {
      const result = loginSchema.safeParse({ email: 'invalid-email', password: 'password123' })
      expect(result.success).toBe(false)
      if (!result.success) {
        const emailError = result.error.errors.find((e) => e.path[0] === 'email')
        expect(emailError?.message).toBe('Enter a valid email address.')
      }
    })

    it('should require password field', () => {
      const result = loginSchema.safeParse({ email: 'test@example.com', password: '' })
      expect(result.success).toBe(false)
      if (!result.success) {
        const passwordError = result.error.errors.find((e) => e.path[0] === 'password')
        expect(passwordError?.message).toBe('Password is required.')
      }
    })

    it('should accept valid credentials', () => {
      const result = loginSchema.safeParse({ email: 'test@example.com', password: 'password123' })
      expect(result.success).toBe(true)
      if (result.success) {
        expect(result.data).toEqual({ email: 'test@example.com', password: 'password123' })
      }
    })

    it('should accept various valid email formats', () => {
      const validEmails = [
        'user@example.com',
        'user.name@example.com',
        'user+tag@example.co.uk',
        'user_name@example.com',
      ]

      validEmails.forEach((email) => {
        const result = loginSchema.safeParse({ email, password: 'password123' })
        expect(result.success).toBe(true, `Email ${email} should be valid`)
      })
    })
  })

  describe('Token Storage', () => {
    beforeEach(() => {
      tokenStorage.clear()
      localStorage.clear()
    })

    afterEach(() => {
      tokenStorage.clear()
    })

    it('should store and retrieve token', () => {
      const token = 'test-jwt-token-12345'
      tokenStorage.set(token)
      expect(tokenStorage.get()).toBe(token)
    })

    it('should clear token', () => {
      tokenStorage.set('test-token')
      tokenStorage.clear()
      expect(tokenStorage.get()).toBeNull()
    })

    it('should handle unavailable storage gracefully', () => {
      // Mock localStorage to throw error
      const originalSetItem = Storage.prototype.setItem
      const originalGetItem = Storage.prototype.getItem
      const originalRemoveItem = Storage.prototype.removeItem

      Storage.prototype.setItem = vi.fn(() => {
        throw new Error('Storage unavailable')
      })
      Storage.prototype.getItem = vi.fn(() => {
        throw new Error('Storage unavailable')
      })
      Storage.prototype.removeItem = vi.fn(() => {
        throw new Error('Storage unavailable')
      })

      // These should not throw
      expect(() => tokenStorage.set('token')).not.toThrow()
      expect(() => tokenStorage.get()).not.toThrow()
      expect(() => tokenStorage.clear()).not.toThrow()

      // Restore
      Storage.prototype.setItem = originalSetItem
      Storage.prototype.getItem = originalGetItem
      Storage.prototype.removeItem = originalRemoveItem
    })
  })

  describe('Error Normalization', () => {
    it('should normalize backend error envelope 1', async () => {
      const { normalizeApiError } = await import('@/lib/api')
      const axios = await import('axios')

      // Create a proper Axios error
      const mockError = new axios.AxiosError(
        'Request failed',
        'ERR_BAD_REQUEST',
        undefined,
        { method: 'post', url: '/auth/login' } as any,
        {
          status: 401,
          statusText: 'Unauthorized',
          headers: {},
          config: {} as any,
          data: {
            error: {
              code: 'INVALID_CREDENTIALS',
              message: 'Email or password is incorrect.',
            },
          },
        } as any,
      )

      const normalized = normalizeApiError(mockError)
      expect(normalized.code).toBe('INVALID_CREDENTIALS')
      expect(normalized.message).toBe('Email or password is incorrect.')
      expect(normalized.status).toBe(401)
    })

    it('should handle network errors', async () => {
      const { normalizeApiError } = await import('@/lib/api')
      const axios = await import('axios')

      // Create an Axios error with no response (network error)
      const mockError = new axios.AxiosError(
        'Network Error',
        'ERR_NETWORK',
        undefined,
        { method: 'post', url: '/auth/login' } as any,
      )

      const normalized = normalizeApiError(mockError)
      expect(normalized.code).toBe('NETWORK_ERROR')
      expect(normalized.status).toBe(0)
    })

    it('should normalize a bodyless 403 to FORBIDDEN, not a generic HTTP error', async () => {
      // A permission failure must stay distinguishable from an expired session:
      // treating 403 like 401 would sign the user out of a valid session and
      // send them round a login loop that cannot fix the problem.
      const { normalizeApiError } = await import('@/lib/api')
      const axios = await import('axios')

      const mockError = new axios.AxiosError(
        'Request failed',
        'ERR_BAD_REQUEST',
        undefined,
        { method: 'post', url: '/sessions' } as any,
        {
          status: 403,
          statusText: 'Forbidden',
          headers: {},
          config: {} as any,
          data: undefined,
        } as any,
      )

      const normalized = normalizeApiError(mockError)
      expect(normalized.code).toBe('FORBIDDEN')
      expect(normalized.status).toBe(403)
      expect(normalized.message).toMatch(/permission/i)
    })

    it('should map FORBIDDEN to a permission message, not a sign-in prompt', async () => {
      const { getAuthErrorMessage } = await import('@/lib/error-messages')

      const message = getAuthErrorMessage({
        code: 'FORBIDDEN',
        message: 'Forbidden',
        status: 403,
      })

      expect(message).toMatch(/permission/i)
      expect(message).not.toMatch(/sign in again/i)
    })
  })
})
