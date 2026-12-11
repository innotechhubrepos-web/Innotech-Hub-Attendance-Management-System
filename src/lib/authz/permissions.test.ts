import { describe, it, expect } from 'vitest'
import {
  can,
  canAll,
  canAny,
  roleCan,
  permissionsForRole,
  ROLE_PERMISSIONS,
  type Permission,
} from './permissions'

const admin = { role: 'admin' as const }
const member = { role: 'member' as const }

describe('can', () => {
  it('grants admin-only capabilities to admins', () => {
    expect(can(admin, 'activities:review')).toBe(true)
    expect(can(admin, 'templates:manage')).toBe(true)
    expect(can(admin, 'reports:export')).toBe(true)
  })

  it('denies admin-only capabilities to members', () => {
    expect(can(member, 'activities:review')).toBe(false)
    expect(can(member, 'templates:manage')).toBe(false)
    expect(can(member, 'reports:export')).toBe(false)
    expect(can(member, 'events:create')).toBe(false)
  })

  it('grants member capabilities to members', () => {
    expect(can(member, 'attendance:check_in')).toBe(true)
    expect(can(member, 'evidence:upload')).toBe(true)
    expect(can(member, 'tickets:create')).toBe(true)
  })

  it('denies member-only capabilities to admins', () => {
    // An admin monitors attendance; they do not check themselves in.
    expect(can(admin, 'attendance:check_in')).toBe(false)
    expect(can(admin, 'tickets:create')).toBe(false)
  })

  it('denies everything to a signed-out user', () => {
    expect(can(null, 'events:view')).toBe(false)
    expect(can(undefined, 'notifications:view')).toBe(false)
  })

  it('denies everything for an unknown role', () => {
    // Defensive: a role that slipped past validation grants nothing.
    expect(can({ role: 'ghost' as never }, 'events:view')).toBe(false)
  })
})

describe('roleCan', () => {
  it('handles an undefined role', () => {
    expect(roleCan(undefined, 'events:view')).toBe(false)
  })
})

describe('canAll / canAny', () => {
  const mixed: Permission[] = ['events:view', 'templates:manage']

  it('canAll requires every permission', () => {
    expect(canAll(admin, mixed)).toBe(true)
    expect(canAll(member, mixed)).toBe(false)
  })

  it('canAny requires only one', () => {
    expect(canAny(member, mixed)).toBe(true) // holds events:view
    expect(canAny(member, ['templates:manage', 'reports:export'])).toBe(false)
  })

  it('treats an empty list as vacuously true for canAll', () => {
    expect(canAll(member, [])).toBe(true)
  })

  it('treats an empty list as false for canAny', () => {
    expect(canAny(admin, [])).toBe(false)
  })
})

describe('permission catalog integrity', () => {
  it('defines a permission set for every role', () => {
    expect(Object.keys(ROLE_PERMISSIONS).sort()).toEqual(['admin', 'member'])
  })

  it('gives both roles a non-empty capability set', () => {
    expect(permissionsForRole('admin').length).toBeGreaterThan(0)
    expect(permissionsForRole('member').length).toBeGreaterThan(0)
  })

  it('keeps privileged capabilities out of the member role', () => {
    // Regression guard: a copy-paste into MEMBER_PERMISSIONS would silently
    // expose admin surfaces in the UI.
    const memberPerms = permissionsForRole('member')
    const privileged: Permission[] = [
      'activities:review',
      'templates:manage',
      'reports:export',
      'events:create',
      'events:close',
      'tickets:moderate',
      'attendance:view_all',
    ]
    for (const permission of privileged) {
      expect(memberPerms).not.toContain(permission)
    }
  })
})
