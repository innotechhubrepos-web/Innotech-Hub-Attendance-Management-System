import { describe, it, expect, vi } from 'vitest'
import { renderHook } from '@testing-library/react'
import { usePermissions } from './use-permissions'
import type { User } from '@/types/auth'

const mockUser = vi.fn<() => User | null>()
vi.mock('@/hooks/use-auth', () => ({
  useAuth: () => ({ user: mockUser() }),
}))

const admin: User = { id: '1', full_name: 'Ada', email: 'a@x.c', role: 'admin' }
const member: User = { id: '2', full_name: 'Mo', email: 'm@x.c', role: 'member' }

describe('usePermissions', () => {
  it('grants admin capabilities to an admin', () => {
    mockUser.mockReturnValue(admin)
    const { result } = renderHook(() => usePermissions())

    expect(result.current.can('activities:review')).toBe(true)
    expect(result.current.can('reports:export')).toBe(true)
  })

  it('denies admin capabilities to a member', () => {
    mockUser.mockReturnValue(member)
    const { result } = renderHook(() => usePermissions())

    expect(result.current.can('activities:review')).toBe(false)
    expect(result.current.can('templates:manage')).toBe(false)
  })

  it('grants member capabilities to a member', () => {
    mockUser.mockReturnValue(member)
    const { result } = renderHook(() => usePermissions())

    expect(result.current.can('attendance:check_in')).toBe(true)
    expect(result.current.can('evidence:upload')).toBe(true)
  })

  it('denies everything to a signed-out user', () => {
    mockUser.mockReturnValue(null)
    const { result } = renderHook(() => usePermissions())

    expect(result.current.can('events:view')).toBe(false)
    expect(result.current.canAny(['events:view', 'reports:view'])).toBe(false)
  })

  it('supports canAll and canAny', () => {
    mockUser.mockReturnValue(admin)
    const { result } = renderHook(() => usePermissions())

    expect(result.current.canAll(['events:view', 'reports:export'])).toBe(true)
    expect(result.current.canAll(['events:view', 'attendance:check_in'])).toBe(false)
    expect(result.current.canAny(['attendance:check_in', 'reports:export'])).toBe(true)
  })
})
