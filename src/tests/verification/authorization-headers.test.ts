/**
 * Verification Test: API Authorization Headers
 * 
 * Task: Verify that API requests include proper authorization headers
 * 
 * This test verifies:
 * 1. Authorization headers are automatically included in API requests
 * 2. Tokens are properly formatted as Bearer tokens
 * 3. Headers are included in all authenticated requests
 * 4. Missing/invalid tokens result in proper error responses
 */

import { describe, it, expect, beforeEach, vi } from 'vitest'
import axios from 'axios'
import MockAdapter from 'axios-mock-adapter'
import { api, normalizeApiError } from '@/lib/api'
import { tokenStorage, setTokenStorageStrategy } from '@/utils/storage'

describe('Authorization Header Verification', () => {
  let mock: MockAdapter

  beforeEach(() => {
    // Setup axios mock adapter
    mock = new MockAdapter(api)
    
    // Use localStorage strategy for testing
    setTokenStorageStrategy('localStorage')
    tokenStorage.clear()
  })

  afterEach(() => {
    mock.reset()
    tokenStorage.clear()
  })

  describe('Token Injection', () => {
    it('should include Authorization header with Bearer token when token is present', async () => {
      const mockToken = 'test-jwt-token-12345'
      tokenStorage.set(mockToken)

      // Mock successful response
      mock.onGet('/test-endpoint').reply((config) => {
        // Verify the Authorization header
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        return [200, { success: true, data: {} }]
      })

      await api.get('/test-endpoint')
    })

    it('should NOT include Authorization header when no token is present', async () => {
      tokenStorage.clear()

      mock.onGet('/test-endpoint').reply((config) => {
        // Verify Authorization header is not set
        expect(config.headers?.Authorization).toBeUndefined()
        return [200, { success: true, data: {} }]
      })

      await api.get('/test-endpoint')
    })

    it('should format token as "Bearer <token>"', async () => {
      const mockToken = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.test'
      tokenStorage.set(mockToken)

      mock.onPost('/activities').reply((config) => {
        const authHeader = config.headers?.Authorization as string
        expect(authHeader).toMatch(/^Bearer .+$/)
        expect(authHeader).toBe(`Bearer ${mockToken}`)
        return [201, { id: '123', title: 'Test Activity' }]
      })

      await api.post('/activities', { title: 'Test Activity' })
    })
  })

  describe('All Request Types', () => {
    const mockToken = 'test-token-xyz'

    beforeEach(() => {
      tokenStorage.set(mockToken)
    })

    it('should include Authorization header in GET requests', async () => {
      mock.onGet('/activities').reply((config) => {
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        return [200, []]
      })

      await api.get('/activities')
    })

    it('should include Authorization header in POST requests', async () => {
      mock.onPost('/activities').reply((config) => {
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        return [201, { id: '123' }]
      })

      await api.post('/activities', { title: 'New Activity' })
    })

    it('should include Authorization header in PATCH requests', async () => {
      mock.onPatch('/activities/123').reply((config) => {
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        return [200, { id: '123', title: 'Updated' }]
      })

      await api.patch('/activities/123', { title: 'Updated' })
    })

    it('should include Authorization header in DELETE requests', async () => {
      mock.onDelete('/activities/123').reply((config) => {
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        return [204]
      })

      await api.delete('/activities/123')
    })

    it('should include Authorization header in PUT requests', async () => {
      mock.onPut('/activities/123').reply((config) => {
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        return [200, { id: '123' }]
      })

      await api.put('/activities/123', { title: 'Replaced' })
    })
  })

  describe('Error Handling', () => {
    it('should handle 401 Unauthorized errors when token is invalid', async () => {
      tokenStorage.set('invalid-token')

      mock.onGet('/activities').reply(401, {
        error: { code: 'UNAUTHORIZED', message: 'Invalid or expired token' }
      })

      try {
        await api.get('/activities')
        expect.fail('Should have thrown an error')
      } catch (error: unknown) {
        const apiError = error as { status?: number; code?: string }
        // The error is already normalized by the interceptor
        expect(apiError.status).toBe(401)
        expect(apiError.code).toBe('UNAUTHORIZED')
      }
    })

    it('should handle 403 Forbidden errors for insufficient permissions', async () => {
      tokenStorage.set('valid-member-token')

      mock.onPost('/activities').reply(403, {
        error: { code: 'FORBIDDEN', message: 'Admin access required' }
      })

      try {
        await api.post('/activities', { title: 'New Activity' })
        expect.fail('Should have thrown an error')
      } catch (error: unknown) {
        const apiError = error as { status?: number; code?: string; message?: string }
        // The error is already normalized by the interceptor
        expect(apiError.status).toBe(403)
        expect(apiError.code).toBe('FORBIDDEN')
        // Verify it's a permission-related error (either the backend message or the default 403 message)
        expect(apiError.message).toBeDefined()
        expect(['Admin access required', 'You do not have permission to perform this action.']).toContain(apiError.message)
      }
    })

    it('should clear token on 401 response', async () => {
      const mockToken = 'expired-token'
      tokenStorage.set(mockToken)

      // Verify token is set
      expect(tokenStorage.get()).toBe(mockToken)

      mock.onGet('/activities').reply(401, {
        error: { code: 'UNAUTHORIZED', message: 'Token expired' }
      })

      try {
        await api.get('/activities')
      } catch (error) {
        // Token should be cleared after 401
        expect(tokenStorage.get()).toBeNull()
      }
    })
  })

  describe('Activity-Specific Requests', () => {
    const mockToken = 'admin-token-123'

    beforeEach(() => {
      tokenStorage.set(mockToken)
    })

    it('should include auth header when creating activities', async () => {
      mock.onPost('/activities').reply((config) => {
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        expect(config.headers?.['Content-Type']).toBe('application/json')
        return [201, { id: 'act-123', title: 'New Activity' }]
      })

      await api.post('/activities', {
        title: 'Training Session',
        category: 'training',
        priority: 'high',
      })
    })

    it('should include auth header when updating activities', async () => {
      mock.onPatch('/activities/act-123').reply((config) => {
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        return [200, { id: 'act-123', title: 'Updated Activity' }]
      })

      await api.patch('/activities/act-123', { title: 'Updated Activity' })
    })

    it('should include auth header when publishing activities', async () => {
      mock.onPost('/activities/act-123/publish').reply((config) => {
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        return [200, { id: 'act-123', status: 'published' }]
      })

      await api.post('/activities/act-123/publish', {})
    })

    it('should include auth header when canceling activities', async () => {
      mock.onPost('/activities/act-123/cancel').reply((config) => {
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        return [200, { id: 'act-123', status: 'cancelled' }]
      })

      await api.post('/activities/act-123/cancel', { reason: 'Test cancellation' })
    })

    it('should include auth header when archiving activities', async () => {
      mock.onPost('/activities/act-123/archive').reply((config) => {
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        return [200, { id: 'act-123', status: 'archived' }]
      })

      await api.post('/activities/act-123/archive', {})
    })

    it('should include auth header when fetching activity list', async () => {
      mock.onGet('/activities').reply((config) => {
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        return [200, []]
      })

      await api.get('/activities', {
        params: { status: 'published', priority: 'high' }
      })
    })

    it('should include auth header when fetching activity details', async () => {
      mock.onGet('/activities/act-123').reply((config) => {
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        return [200, { id: 'act-123', title: 'Activity Details' }]
      })

      await api.get('/activities/act-123')
    })
  })

  describe('Content-Type Header', () => {
    it('should include Content-Type: application/json by default', async () => {
      tokenStorage.set('test-token')

      mock.onPost('/activities').reply((config) => {
        expect(config.headers?.['Content-Type']).toBe('application/json')
        return [201, { id: '123' }]
      })

      await api.post('/activities', { title: 'Test' })
    })

    it('should include both Content-Type and Authorization headers', async () => {
      const mockToken = 'test-token-456'
      tokenStorage.set(mockToken)

      mock.onPost('/activities').reply((config) => {
        expect(config.headers?.['Content-Type']).toBe('application/json')
        expect(config.headers?.Authorization).toBe(`Bearer ${mockToken}`)
        return [201, { id: '123' }]
      })

      await api.post('/activities', { title: 'Test' })
    })
  })

  describe('Cookie Strategy', () => {
    it('should NOT set Authorization header when using cookie strategy', async () => {
      // Switch to cookie strategy
      setTokenStorageStrategy('cookie')

      mock.onGet('/activities').reply((config) => {
        // Cookie strategy should not set Authorization header
        expect(config.headers?.Authorization).toBeUndefined()
        return [200, []]
      })

      await api.get('/activities')
    })
  })
})
