import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '@/hooks/use-auth'
import { canAll, canAny, type Permission } from '@/lib/authz/permissions'

export interface RequirePermissionProps {
  /** User must hold EVERY listed permission. */
  all?: readonly Permission[]
  /** User must hold AT LEAST ONE listed permission. */
  any?: readonly Permission[]
  /** Where to send an authenticated user who lacks the permission. */
  redirectTo?: string
}

/**
 * Authorization guard, expressed in capabilities rather than roles.
 *
 * Separation of concerns across the route tree:
 *   • <ProtectedRoute>     — authentication: is there a session at all?
 *   • <RequirePermission>  — authorization: may this session do this thing?
 *   • <RoleRoute>          — coarse role partitioning of the route tree.
 *
 * Assumes it renders inside <ProtectedRoute>, so a missing user here means the
 * session is gone rather than merely under-privileged, and we return to login.
 *
 * As always: UX only. The backend authorizes every request independently.
 */
export function RequirePermission({
  all,
  any,
  redirectTo = '/unauthorized',
}: RequirePermissionProps) {
  const { user } = useAuth()

  if (!user) {
    return <Navigate to="/login" replace />
  }

  const satisfiesAll = all ? canAll(user, all) : true
  const satisfiesAny = any ? canAny(user, any) : true

  if (!satisfiesAll || !satisfiesAny) {
    return <Navigate to={redirectTo} replace />
  }

  return <Outlet />
}
