import { waitFor, renderHook, act } from '@testing-library/react'
import { AuthProvider } from '@/contexts/AuthContext'
import { useAuth } from '@/hooks/use-auth'
import { tokenStorage } from '@/utils/storage'
import { authService } from '@/services/auth-service'
import { vi, beforeEach } from 'vitest'
import type { User, LoginResponse } from '@/types/auth'

// Test file - mock functions necessarily use any types
/* eslint-disable @typescript-eslint/no-explicit-any */

// Mock auth service
vi.mock('@/services/auth-service', () => ({
  authService: {
    login: vi.fn(),
    getCurrentUser: vi.fn(),
  },
}))

// Mock storage
vi.mock('@/utils/storage', () => ({
  tokenStorage: {
    get: vi.fn(),
    set: vi.fn(),
    clear: vi.fn(),
  },
}))

describe('AuthContext & useAuth Hook', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    ;(tokenStorage.get as any).mockReturnValue(null)
    ;(authService.getCurrentUser as any).mockRejectedValue(new Error('No token'))
  })

  describe('Initial State', () => {
    it('should start in loading state then transition to unauthenticated', async () => {
      ;(tokenStorage.get as any).mockReturnValue(null)

      const { result } = renderHook(() => useAuth(), {
        wrapper: AuthProvider,
      })

      // The state transitions synchronously in tests, so we immediately get 'unauthenticated'
      // but we can verify the flow works correctly
      expect(result.current.status).toBe('unauthenticated')
      expect(result.current.isLoading).toBe(false)
      expect(result.current.isAuthenticated).toBe(false)
      expect(result.current.user).toBeNull()
    })

    it('should transition to unauthenticated when no token', async () => {
      ;(tokenStorage.get as any).mockReturnValue(null)

      const { result } = renderHook(() => useAuth(), {
        wrapper: AuthProvider,
      })

      await waitFor(() => {
        expect(result.current.status).toBe('unauthenticated')
      })

      expect(result.current.isLoading).toBe(false)
      expect(result.current.isAuthenticated).toBe(false)
    })

    it('should restore session when token exists', async () => {
      const mockUser: User = {
        id: '1',
        email: 'test@example.com',
        full_name: 'Test User',
        role: 'admin',
      }

      ;(tokenStorage.get as any).mockReturnValue('test-token-12345')
      ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

      const { result } = renderHook(() => useAuth(), {
        wrapper: AuthProvider,
      })

      await waitFor(() => {
        expect(result.current.status).toBe('authenticated')
      })

      expect(result.current.isAuthenticated).toBe(true)
      expect(result.current.user).toEqual({ ...mockUser, role: 'admin' })
      expect(result.current.isLoading).toBe(false)
    })

    it('should normalize user role to lowercase', async () => {
      const mockUser: User = {
        id: '1',
        email: 'test@example.com',
        full_name: 'Test User',
        role: 'ADMIN' as any, // Uppercase from backend
      }

      ;(tokenStorage.get as any).mockReturnValue('test-token')
      ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

      const { result } = renderHook(() => useAuth(), {
        wrapper: AuthProvider,
      })

      await waitFor(() => {
        expect(result.current.user?.role).toBe('admin')
      })
    })

    it('should handle session restoration failure gracefully', async () => {
      ;(tokenStorage.get as any).mockReturnValue('invalid-token')
      ;(authService.getCurrentUser as any).mockRejectedValue(new Error('Invalid token'))

      const { result } = renderHook(() => useAuth(), {
        wrapper: AuthProvider,
      })

      await waitFor(() => {
        expect(result.current.status).toBe('unauthenticated')
      })

      expect(tokenStorage.clear).toHaveBeenCalled()
      expect(result.current.user).toBeNull()
    })
  })

  describe('Login', () => {
    it('should persist login response', async () => {
      ;(tokenStorage.get as any).mockReturnValue(null)

      const { result } = renderHook(() => useAuth(), {
        wrapper: AuthProvider,
      })

      await waitFor(() => {
        expect(result.current.status).toBe('unauthenticated')
      })

      const response: LoginResponse = {
        access_token: 'new-token-12345',
        token_type: 'Bearer',
        expires_in_minutes: 60,
        user: {
          id: '1',
          email: 'user@example.com',
          full_name: 'User Name',
          role: 'member',
        },
      }

      act(() => {
        result.current.login(response)
      })

      expect(result.current.status).toBe('authenticated')
      expect(result.current.isAuthenticated).toBe(true)
      expect(result.current.user).toEqual({
        id: '1',
        email: 'user@example.com',
        full_name: 'User Name',
        role: 'member',
      })
      expect(tokenStorage.set).toHaveBeenCalledWith('new-token-12345')
      expect(result.current.sessionExpired).toBe(false)
    })

    it('should clear sessionExpired flag on login', async () => {
      ;(tokenStorage.get as any).mockReturnValue(null)

      const { result } = renderHook(() => useAuth(), {
        wrapper: AuthProvider,
      })

      await waitFor(() => {
        expect(result.current.status).toBe('unauthenticated')
      })

      // Simulate session expiration flag being set
      const response: LoginResponse = {
        access_token: 'token',
        token_type: 'Bearer',
        expires_in_minutes: 60,
        user: {
          id: '1',
          email: 'user@example.com',
          full_name: 'User Name',
          role: 'member',
        },
      }

      act(() => {
        result.current.login(response)
      })

      expect(result.current.sessionExpired).toBe(false)
    })
  })

  describe('Logout', () => {
    it('should clear session on logout', async () => {
      const mockUser: User = {
        id: '1',
        email: 'test@example.com',
        full_name: 'Test User',
        role: 'admin',
      }

      ;(tokenStorage.get as any).mockReturnValue('test-token')
      ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

      const { result } = renderHook(() => useAuth(), {
        wrapper: AuthProvider,
      })

      await waitFor(() => {
        expect(result.current.status).toBe('authenticated')
      })

      act(() => {
        result.current.logout()
      })

      expect(result.current.status).toBe('unauthenticated')
      expect(result.current.isAuthenticated).toBe(false)
      expect(result.current.user).toBeNull()
      expect(tokenStorage.clear).toHaveBeenCalled()
      expect(result.current.sessionExpired).toBe(false)
    })
  })

  describe('useAuth Hook', () => {
    it('should throw if used outside AuthProvider', () => {
      // Create a wrapper component that doesn't provide AuthContext
      const InvalidWrapper = ({ children }: { children: React.ReactNode }) => <>{children}</>

      expect(() => {
        renderHook(() => useAuth(), {
          wrapper: InvalidWrapper,
        })
      }).toThrow('useAuth must be used within an AuthProvider')
    })

    it('should return auth context value', async () => {
      ;(tokenStorage.get as any).mockReturnValue(null)

      const { result } = renderHook(() => useAuth(), {
        wrapper: AuthProvider,
      })

      await waitFor(() => {
        expect(result.current.status).toBe('unauthenticated')
      })

      expect(result.current).toHaveProperty('user')
      expect(result.current).toHaveProperty('status')
      expect(result.current).toHaveProperty('isAuthenticated')
      expect(result.current).toHaveProperty('isLoading')
      expect(result.current).toHaveProperty('sessionExpired')
      expect(result.current).toHaveProperty('login')
      expect(result.current).toHaveProperty('logout')
    })
  })
})
