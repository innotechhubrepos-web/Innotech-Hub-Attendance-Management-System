/**
 * Central authorization model.
 *
 * ─────────────────────────────────────────────────────────────────────────────
 * THIS IS A UX LAYER, NOT A SECURITY BOUNDARY.
 * ─────────────────────────────────────────────────────────────────────────────
 * Everything here runs in the user's browser, where it can be edited at will.
 * Its only job is to avoid showing people doors they cannot open. The backend
 * remains the sole authority on access and MUST re-check every request; a
 * frontend that hides a button has not protected the endpoint behind it.
 *
 * Why a permission catalog instead of `user.role === 'admin'` checks:
 * scattered role comparisons are impossible to audit and drift apart as
 * features land. Naming the capability ("can this user review submissions?")
 * keeps the rule in one place and lets roles change without a codebase sweep.
 */

import type { User, UserRole } from '@/types/auth'

/**
 * Every capability the UI gates on. Named as `resource:action` so the catalog
 * stays readable as it grows.
 */
export type Permission =
  // Events / sessions
  | 'events:view'
  | 'events:create'
  | 'events:close'
  | 'events:monitor'
  // Attendance
  | 'attendance:check_in'
  | 'attendance:view_own'
  | 'attendance:view_all'
  // Activities
  | 'activities:view_own'
  | 'activities:view_all'
  | 'activities:create'
  | 'activities:assign'
  | 'activities:submit'
  | 'activities:review'
  // Evidence
  | 'evidence:upload'
  | 'evidence:view'
  // Templates
  | 'templates:view'
  | 'templates:manage'
  // Reports
  | 'reports:view'
  | 'reports:export'
  // Emergency tickets
  | 'tickets:create'
  | 'tickets:moderate'
  // Notifications
  | 'notifications:view'

const ADMIN_PERMISSIONS: readonly Permission[] = [
  'events:view',
  'events:create',
  'events:close',
  'events:monitor',
  'attendance:view_all',
  'activities:view_all',
  'activities:create',
  'activities:assign',
  'activities:review',
  'evidence:view',
  'templates:view',
  'templates:manage',
  'reports:view',
  'reports:export',
  'tickets:moderate',
  'notifications:view',
]

const MEMBER_PERMISSIONS: readonly Permission[] = [
  'events:view',
  'attendance:check_in',
  'attendance:view_own',
  'activities:view_own',
  'activities:submit',
  'evidence:upload',
  'evidence:view',
  'tickets:create',
  'notifications:view',
]

/**
 * Role → capability map. The single source of truth for what a role may do.
 */
export const ROLE_PERMISSIONS: Readonly<Record<UserRole, ReadonlySet<Permission>>> = {
  admin: new Set(ADMIN_PERMISSIONS),
  member: new Set(MEMBER_PERMISSIONS),
}

/** Does this role hold the given permission? */
export function roleCan(role: UserRole | undefined, permission: Permission): boolean {
  if (!role) return false
  return ROLE_PERMISSIONS[role]?.has(permission) ?? false
}

/**
 * Does this user hold the given permission?
 * A null/undefined user (signed out, or session still restoring) holds none.
 */
export function can(user: Pick<User, 'role'> | null | undefined, permission: Permission): boolean {
  return roleCan(user?.role, permission)
}

/** True when the user holds EVERY listed permission. */
export function canAll(
  user: Pick<User, 'role'> | null | undefined,
  permissions: readonly Permission[],
): boolean {
  return permissions.every((permission) => can(user, permission))
}

/** True when the user holds AT LEAST ONE of the listed permissions. */
export function canAny(
  user: Pick<User, 'role'> | null | undefined,
  permissions: readonly Permission[],
): boolean {
  return permissions.some((permission) => can(user, permission))
}

/** All permissions granted to a role — useful for diagnostics and tests. */
export function permissionsForRole(role: UserRole): readonly Permission[] {
  return [...(ROLE_PERMISSIONS[role] ?? [])]
}
