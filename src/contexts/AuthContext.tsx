import { createContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { authService } from '@/services/auth-service'
import { setUnauthorizedHandler } from '@/lib/api'
import { queryClient } from '@/lib/query-client'
import { tokenStorage } from '@/utils/storage'
import type { LoginResponse, User, UserRole } from '@/types/auth'

export type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated'

export interface AuthContextValue {
  user: User | null
  status: AuthStatus
  isAuthenticated: boolean
  isLoading: boolean
  /** True when the session ended because the token expired / was rejected (401), as opposed to an explicit logout. */
  sessionExpired: boolean
  /** Persist a successful login (token + profile). */
  login: (response: LoginResponse) => void
  /** Clear the session locally. */
  logout: () => void
}

// eslint-disable-next-line react-refresh/only-export-components
export const AuthContext = createContext<AuthContextValue | undefined>(undefined)

/** Normalize the backend role to lowercase so comparisons are casing-safe. */
function normalizeUser(user: User): User {
  return { ...user, role: String(user.role).toLowerCase() as UserRole }
}

/**
 * Drop every cached server response when a session ends.
 *
 * TanStack Query keys are scoped by resource, not by user, so without this the
 * previous account's activities, notifications and attendance stay in memory
 * after logout — and render for the next person to sign in on the same device
 * before their own data arrives. Volunteers share phones in the field, so this
 * is a real disclosure, not a theoretical one.
 *
 * The shared singleton is imported directly rather than via `useQueryClient()`
 * so that AuthProvider keeps working when it is rendered without a
 * QueryClientProvider (as some tests do).
 */
function clearCachedServerState(): void {
  queryClient.clear()
}

/**
 * Frontend owns authentication state (state management doc §4.2).
 * On mount it attempts to restore a session from a stored token via GET /me.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [status, setStatus] = useState<AuthStatus>('loading')
  const [sessionExpired, setSessionExpired] = useState(false)

  // Restore session on first load.
  useEffect(() => {
    let active = true
    const token = tokenStorage.get()

    if (!token) {
      setStatus('unauthenticated')
      return
    }

    authService
      .getCurrentUser()
      .then((profile) => {
        if (!active) return
        setUser(normalizeUser(profile))
        setStatus('authenticated')
      })
      .catch(() => {
        if (!active) return
        tokenStorage.clear()
        setUser(null)
        setStatus('unauthenticated')
      })

    return () => {
      active = false
    }
  }, [])

  // Let the API client reset auth state when it sees a 401 (expired/invalid token).
  useEffect(() => {
    setUnauthorizedHandler(() => {
      clearCachedServerState()
      setUser(null)
      setStatus('unauthenticated')
      setSessionExpired(true)
    })
    return () => setUnauthorizedHandler(null)
  }, [])

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      status,
      isAuthenticated: status === 'authenticated',
      isLoading: status === 'loading',
      sessionExpired,
      login: (response: LoginResponse) => {
        // Clear before adopting the new session: whatever is cached belongs to
        // whoever was signed in previously.
        clearCachedServerState()
        tokenStorage.set(response.access_token)
        setUser(normalizeUser(response.user))
        setStatus('authenticated')
        setSessionExpired(false)
      },
      logout: () => {
        clearCachedServerState()
        tokenStorage.clear()
        setUser(null)
        setStatus('unauthenticated')
        setSessionExpired(false)
      },
    }),
    [user, status, sessionExpired],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
