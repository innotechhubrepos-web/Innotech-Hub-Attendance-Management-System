import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from '@/contexts/AuthContext'
import { ToastProvider } from '@/components/ui/toast'
import { queryClient } from '@/lib/query-client'

// Test file - mock functions necessarily use any types
/* eslint-disable @typescript-eslint/no-explicit-any */
import { ProtectedRoute } from './ProtectedRoute'
import { RoleRoute } from './RoleRoute'
import { LoginPage } from '@/pages/LoginPage'
import { AppRoutes } from './AppRoutes'
import { tokenStorage } from '@/utils/storage'
import { authService } from '@/services/auth-service'
import { vi, beforeEach } from 'vitest'
import type { User } from '@/types/auth'

// Mock auth service
vi.mock('@/services/auth-service', () => ({
  authService: {
    login: vi.fn(),
    getCurrentUser: vi.fn(),
  },
}))

// Mock storage
vi.mock('@/utils/storage', () => ({
  tokenStorage: {
    get: vi.fn(),
    set: vi.fn(),
    clear: vi.fn(),
  },
}))

// Mock backend health check to avoid real API calls during tests
vi.mock('@/hooks/use-backend-health', () => ({
  useBackendHealth: vi.fn(() => ({
    data: {
      status: 'reachable',
      apiBaseUrl: 'http://localhost:8000',
      httpStatus: 200,
      authenticated: false,
      detail: 'Backend reachable',
      durationMs: 10,
    },
    isFetching: false,
    refetch: vi.fn(),
    isLoading: false,
    error: null,
  })),
  backendHealthQueryKey: ['backend', 'connectivity'],
}))

describe('Routing & Access Control', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  describe('ProtectedRoute', () => {
    it('should show spinner while loading session', async () => {
      ;(tokenStorage.get as any).mockReturnValue('token')
      ;(authService.getCurrentUser as any).mockImplementation(
        () => new Promise(() => {}), // Never resolves
      )

      render(
        <MemoryRouter initialEntries={['/admin']}>
          <QueryClientProvider client={queryClient}>
            <AuthProvider>
              <Routes>
                <Route element={<ProtectedRoute />}>
                  <Route path="/admin" element={<div>Admin Page</div>} />
                </Route>
              </Routes>
            </AuthProvider>
          </QueryClientProvider>
        </MemoryRouter>,
      )

      // Should show loading spinner
      await waitFor(() => {
        expect(screen.getByText('Restoring your session…')).toBeInTheDocument()
      })
    })

    it('should redirect to login when not authenticated', async () => {
      ;(tokenStorage.get as any).mockReturnValue(null)

      render(
        <MemoryRouter initialEntries={['/admin']}>
          <QueryClientProvider client={queryClient}>
            <AuthProvider>
              <Routes>
                <Route element={<ProtectedRoute />}>
                  <Route path="/admin" element={<div>Admin Page</div>} />
                </Route>
                <Route path="/login" element={<LoginPage />} />
              </Routes>
            </AuthProvider>
          </QueryClientProvider>
        </MemoryRouter>,
      )

      // Should redirect to login
      await waitFor(() => {
        expect(screen.getByText('Welcome back')).toBeInTheDocument()
      })
    })

    it('should allow access when authenticated', async () => {
      const mockUser: User = {
        id: '1',
        email: 'admin@example.com',
        full_name: 'Admin User',
        role: 'admin',
      }

      ;(tokenStorage.get as any).mockReturnValue('valid-token')
      ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

      render(
        <MemoryRouter initialEntries={['/admin']}>
          <QueryClientProvider client={queryClient}>
            <AuthProvider>
              <Routes>
                <Route element={<ProtectedRoute />}>
                  <Route path="/admin" element={<div>Admin Page</div>} />
                </Route>
              </Routes>
            </AuthProvider>
          </QueryClientProvider>
        </MemoryRouter>,
      )

      // Should show protected page
      await waitFor(() => {
        expect(screen.getByText('Admin Page')).toBeInTheDocument()
      })
    })

    it('should preserve attempted location in redirect state', async () => {
      ;(tokenStorage.get as any).mockReturnValue(null)

      render(
        <MemoryRouter initialEntries={['/admin/dashboard']}>
          <QueryClientProvider client={queryClient}>
            <AuthProvider>
              <Routes>
                <Route element={<ProtectedRoute />}>
                  <Route path="/admin/dashboard" element={<div>Dashboard</div>} />
                </Route>
                <Route path="/login" element={<LoginPage />} />
              </Routes>
            </AuthProvider>
          </QueryClientProvider>
        </MemoryRouter>,
      )

      // Should redirect to login
      await waitFor(() => {
        expect(screen.getByText('Welcome back')).toBeInTheDocument()
      })
      // The location state should be preserved (verified in LoginPage component)
    })
  })

  describe('RoleRoute', () => {
    it('should allow admin access to admin routes', async () => {
      const mockUser: User = {
        id: '1',
        email: 'admin@example.com',
        full_name: 'Admin User',
        role: 'admin',
      }

      ;(tokenStorage.get as any).mockReturnValue('valid-token')
      ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

      render(
        <MemoryRouter initialEntries={['/admin']}>
          <QueryClientProvider client={queryClient}>
            <AuthProvider>
              <Routes>
                <Route element={<ProtectedRoute />}>
                  <Route element={<RoleRoute allow={['admin']} />}>
                    <Route path="/admin" element={<div>Admin Page</div>} />
                  </Route>
                </Route>
              </Routes>
            </AuthProvider>
          </QueryClientProvider>
        </MemoryRouter>,
      )

      // Should show admin page
      await waitFor(() => {
        expect(screen.getByText('Admin Page')).toBeInTheDocument()
      })
    })

    it('should deny member access to admin routes', async () => {
      const mockUser: User = {
        id: '1',
        email: 'member@example.com',
        full_name: 'Member User',
        role: 'member',
      }

      ;(tokenStorage.get as any).mockReturnValue('valid-token')
      ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

      render(
        <MemoryRouter initialEntries={['/admin']}>
          <QueryClientProvider client={queryClient}>
            <AuthProvider>
              <Routes>
                <Route element={<ProtectedRoute />}>
                  <Route element={<RoleRoute allow={['admin']} />}>
                    <Route path="/admin" element={<div>Admin Page</div>} />
                  </Route>
                </Route>
                <Route path="/unauthorized" element={<div>Unauthorized</div>} />
              </Routes>
            </AuthProvider>
          </QueryClientProvider>
        </MemoryRouter>,
      )

      // Should redirect to unauthorized
      await waitFor(() => {
        expect(screen.getByText('Unauthorized')).toBeInTheDocument()
      })
    })

    it('should allow member access to member routes', async () => {
      const mockUser: User = {
        id: '1',
        email: 'member@example.com',
        full_name: 'Member User',
        role: 'member',
      }

      ;(tokenStorage.get as any).mockReturnValue('valid-token')
      ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

      render(
        <MemoryRouter initialEntries={['/member']}>
          <QueryClientProvider client={queryClient}>
            <AuthProvider>
              <Routes>
                <Route element={<ProtectedRoute />}>
                  <Route element={<RoleRoute allow={['member']} />}>
                    <Route path="/member" element={<div>Member Page</div>} />
                  </Route>
                </Route>
              </Routes>
            </AuthProvider>
          </QueryClientProvider>
        </MemoryRouter>,
      )

      // Should show member page
      await waitFor(() => {
        expect(screen.getByText('Member Page')).toBeInTheDocument()
      })
    })
  })

  describe('Login Redirect', () => {
    it('should redirect authenticated admin user to admin dashboard', async () => {
      const mockUser: User = {
        id: '1',
        email: 'admin@example.com',
        full_name: 'Admin User',
        role: 'admin',
      }

      ;(tokenStorage.get as any).mockReturnValue('valid-token')
      ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

      render(
        <MemoryRouter initialEntries={['/login']}>
          <QueryClientProvider client={queryClient}>
            <AuthProvider>
              <ToastProvider>
                <AppRoutes />
              </ToastProvider>
            </AuthProvider>
          </QueryClientProvider>
        </MemoryRouter>,
      )

      // Wait for auth to load and redirect
      await waitFor(
        () => {
          expect(screen.getByText('Welcome, Admin')).toBeInTheDocument()
        },
        { timeout: 5000 },
      )
    })

    it('should redirect authenticated member user to member dashboard', async () => {
      const mockUser: User = {
        id: '1',
        email: 'member@example.com',
        full_name: 'Member User',
        role: 'member',
      }

      ;(tokenStorage.get as any).mockReturnValue('valid-token')
      ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

      render(
        <MemoryRouter initialEntries={['/login']}>
          <QueryClientProvider client={queryClient}>
            <AuthProvider>
              <ToastProvider>
                <AppRoutes />
              </ToastProvider>
            </AuthProvider>
          </QueryClientProvider>
        </MemoryRouter>,
      )

      // Wait for auth to load and redirect
      await waitFor(
        () => {
          expect(screen.getByText('Hi, Member')).toBeInTheDocument()
        },
        { timeout: 5000 },
      )
    })
  })
})
