import { useMemo } from 'react'
import { useAuth } from '@/hooks/use-auth'
import { can, canAll, canAny, type Permission } from '@/lib/authz/permissions'

export interface PermissionChecks {
  /** Holds this specific permission. */
  can: (permission: Permission) => boolean
  /** Holds every listed permission. */
  canAll: (permissions: readonly Permission[]) => boolean
  /** Holds at least one listed permission. */
  canAny: (permissions: readonly Permission[]) => boolean
}

/**
 * Permission checks for the current user.
 *
 * Use this instead of comparing `user.role` inside components — a component
 * should ask "may this user review submissions?", not "is this user an admin?".
 * That keeps role changes to one file and makes the intent of each gate obvious.
 *
 * Remember this is presentation only; the backend re-authorizes every request.
 */
export function usePermissions(): PermissionChecks {
  const { user } = useAuth()

  return useMemo(
    () => ({
      can: (permission: Permission) => can(user, permission),
      canAll: (permissions: readonly Permission[]) => canAll(user, permissions),
      canAny: (permissions: readonly Permission[]) => canAny(user, permissions),
    }),
    [user],
  )
}
