import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { RequirePermission } from './RequirePermission'
import type { User } from '@/types/auth'

const mockUser = vi.fn<() => User | null>()
vi.mock('@/hooks/use-auth', () => ({
  useAuth: () => ({ user: mockUser() }),
}))

const admin: User = { id: '1', full_name: 'Ada', email: 'a@x.c', role: 'admin' }
const member: User = { id: '2', full_name: 'Mo', email: 'm@x.c', role: 'member' }

function renderGuard(props: React.ComponentProps<typeof RequirePermission>, initial = '/protected') {
  return render(
    <MemoryRouter initialEntries={[initial]}>
      <Routes>
        <Route element={<RequirePermission {...props} />}>
          <Route path="/protected" element={<div>Protected content</div>} />
        </Route>
        <Route path="/login" element={<div>Login screen</div>} />
        <Route path="/unauthorized" element={<div>Unauthorized</div>} />
      </Routes>
    </MemoryRouter>,
  )
}

describe('RequirePermission', () => {
  it('renders the outlet when the user holds the required permission', () => {
    mockUser.mockReturnValue(admin)
    renderGuard({ all: ['activities:review'] })
    expect(screen.getByText('Protected content')).toBeInTheDocument()
  })

  it('redirects to /unauthorized when the permission is missing', () => {
    mockUser.mockReturnValue(member)
    renderGuard({ all: ['activities:review'] })
    expect(screen.getByText('Unauthorized')).toBeInTheDocument()
    expect(screen.queryByText('Protected content')).not.toBeInTheDocument()
  })

  it('redirects a signed-out user to /login, not /unauthorized', () => {
    // No session is an authentication problem, not a permission one — sending
    // them to /unauthorized would strand them with no way forward.
    mockUser.mockReturnValue(null)
    renderGuard({ all: ['events:view'] })
    expect(screen.getByText('Login screen')).toBeInTheDocument()
  })

  it('honours `any` — one matching permission is enough', () => {
    mockUser.mockReturnValue(member)
    renderGuard({ any: ['reports:export', 'attendance:check_in'] })
    expect(screen.getByText('Protected content')).toBeInTheDocument()
  })

  it('blocks when none of the `any` permissions are held', () => {
    mockUser.mockReturnValue(member)
    renderGuard({ any: ['reports:export', 'templates:manage'] })
    expect(screen.getByText('Unauthorized')).toBeInTheDocument()
  })

  it('supports a custom redirect target', () => {
    mockUser.mockReturnValue(member)
    render(
      <MemoryRouter initialEntries={['/protected']}>
        <Routes>
          <Route element={<RequirePermission all={['templates:manage']} redirectTo="/login" />}>
            <Route path="/protected" element={<div>Protected content</div>} />
          </Route>
          <Route path="/login" element={<div>Login screen</div>} />
        </Routes>
      </MemoryRouter>,
    )
    expect(screen.getByText('Login screen')).toBeInTheDocument()
  })
})
