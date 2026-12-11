import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '@/hooks/use-auth'
import { FullPageSpinner } from '@/components/common/FullPageSpinner'

/**
 * Gate for authenticated areas. While the session is being restored we show a
 * spinner; unauthenticated users are sent to /login with the attempted
 * location preserved so they can be returned there after signing in.
 *
 * Note (rules_frontend.md §4): this is UX only — the backend remains the
 * authority on access. It never exposes protected data on its own.
 */
export function ProtectedRoute() {
  const { isAuthenticated, isLoading } = useAuth()
  const location = useLocation()

  if (isLoading) {
    return <FullPageSpinner label="Restoring your session…" />
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location }} />
  }

  return <Outlet />
}
