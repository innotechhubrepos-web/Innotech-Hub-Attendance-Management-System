import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '@/hooks/use-auth'
import type { UserRole } from '@/types/auth'

/**
 * Restrict a branch of the route tree to specific role(s).
 *
 * This is the coarse partition of the app (admin area vs member area).
 * For anything finer-grained, prefer <RequirePermission> with a named
 * capability — it survives role changes and states the intent of the gate.
 *
 * Assumes it is rendered inside <ProtectedRoute> (i.e. the user is already
 * authenticated). UX only: the backend remains the authority on access.
 */
export function RoleRoute({ allow }: { allow: readonly UserRole[] }) {
  const { user } = useAuth()

  if (!user) {
    return <Navigate to="/login" replace />
  }

  if (!allow.includes(user.role)) {
    return <Navigate to="/unauthorized" replace />
  }

  return <Outlet />
}
