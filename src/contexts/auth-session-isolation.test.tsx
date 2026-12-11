/**
 * Session isolation — Section 2 ("Support logout" / "Handle expired authentication").
 *
 * Query keys are scoped by resource, not by user, so ending a session must also
 * empty the cache. Otherwise the next person to sign in on the same device sees
 * the previous account's data render before their own arrives.
 */

import { renderHook, act } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { AuthProvider } from '@/contexts/AuthContext'
import { useAuth } from '@/hooks/use-auth'
import { queryClient } from '@/lib/query-client'
import { tokenStorage } from '@/utils/storage'
import type { LoginResponse } from '@/types/auth'

vi.mock('@/services/auth-service', () => ({
  authService: { login: vi.fn(), getCurrentUser: vi.fn() },
}))

vi.mock('@/utils/storage', () => ({
  tokenStorage: { get: vi.fn(), set: vi.fn(), clear: vi.fn() },
}))

/**
 * Capture the 401 handler AuthProvider registers, so the expiry path can be
 * exercised exactly as the API interceptor would trigger it.
 */
let unauthorizedHandler: (() => void) | null = null
vi.mock('@/lib/api', () => ({
  setUnauthorizedHandler: (handler: (() => void) | null) => {
    unauthorizedHandler = handler
  },
}))

const loginResponse: LoginResponse = {
  access_token: 'token-b',
  token_type: 'bearer',
  expires_in_minutes: 60,
  user: { id: 'user-b', full_name: 'User B', email: 'b@example.com', role: 'member' },
}

/** Seed the cache as though a previous user had browsed the app. */
function seedPreviousUsersData() {
  queryClient.setQueryData(['notifications', 'unread'], [{ id: 'n1', title: 'Private' }])
  queryClient.setQueryData(['events', 'list'], [{ id: 'e1', title: 'Their event' }])
}

function cachedEntryCount() {
  return queryClient.getQueryCache().getAll().length
}

describe('session data isolation', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    queryClient.clear()
    unauthorizedHandler = null
    vi.mocked(tokenStorage.get).mockReturnValue(null)
  })

  it('clears cached server state on logout', () => {
    const { result } = renderHook(() => useAuth(), { wrapper: AuthProvider })

    seedPreviousUsersData()
    expect(cachedEntryCount()).toBeGreaterThan(0)

    act(() => result.current.logout())

    expect(cachedEntryCount()).toBe(0)
    expect(queryClient.getQueryData(['notifications', 'unread'])).toBeUndefined()
  })

  it('clears cached server state when a new session is adopted', () => {
    const { result } = renderHook(() => useAuth(), { wrapper: AuthProvider })

    seedPreviousUsersData()

    act(() => result.current.login(loginResponse))

    // The incoming user must not inherit the outgoing user's cache.
    expect(cachedEntryCount()).toBe(0)
    expect(result.current.user?.id).toBe('user-b')
    expect(result.current.isAuthenticated).toBe(true)
  })

  it('clears cached server state when the token is rejected (401)', () => {
    const { result } = renderHook(() => useAuth(), { wrapper: AuthProvider })

    seedPreviousUsersData()
    expect(unauthorizedHandler).toBeTypeOf('function')

    act(() => unauthorizedHandler?.())

    expect(cachedEntryCount()).toBe(0)
    expect(result.current.isAuthenticated).toBe(false)
    expect(result.current.sessionExpired).toBe(true)
  })

  it('still clears the stored token on logout', () => {
    const { result } = renderHook(() => useAuth(), { wrapper: AuthProvider })

    act(() => result.current.logout())

    expect(tokenStorage.clear).toHaveBeenCalled()
    expect(result.current.isAuthenticated).toBe(false)
    // An explicit logout is not an expiry, so no "session expired" banner.
    expect(result.current.sessionExpired).toBe(false)
  })
})
