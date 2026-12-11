import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from '@/contexts/AuthContext'
import { ToastProvider } from '@/components/ui/toast'
import { queryClient } from '@/lib/query-client'
import { vi, beforeEach, describe, it, expect } from 'vitest'
import type { User } from '@/types/auth'

// Test file - mock functions necessarily use any types
/* eslint-disable @typescript-eslint/no-explicit-any */
import { AppRoutes } from './AppRoutes'
import { tokenStorage } from '@/utils/storage'
import { authService } from '@/services/auth-service'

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

// Mock activity management hooks to prevent actual API calls
vi.mock('@/hooks/use-activity-management', async (importOriginal) => {
  const actual = await importOriginal()
  return {
    ...actual,
    useActivityList: vi.fn(() => ({
      data: { items: [], total: 0 },
      isLoading: false,
      error: null,
    })),
    useActivity: vi.fn(() => ({
      data: null,
      isLoading: false,
      error: null,
    })),
  }
})

// Mock events hook
vi.mock('@/hooks/use-events', async (importOriginal) => {
  const actual = await importOriginal()
  return {
    ...actual,
    useEvents: vi.fn(() => ({
      data: [],
      isPending: false,
    })),
  }
})

describe('Activity Route Protection', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  describe('Admin Activity Routes - Access Control', () => {
    const adminRoutes = [
      { path: '/admin/activities', name: 'Activity List' },
      { path: '/admin/activities/new', name: 'Create Activity' },
      { path: '/admin/activities/123', name: 'Activity Detail' },
      { path: '/admin/activities/123/edit', name: 'Edit Activity' },
    ]

    adminRoutes.forEach(({ path, name }) => {
      it(`should allow admin to access ${name} (${path})`, async () => {
        const mockUser: User = {
          id: '1',
          email: 'admin@example.com',
          full_name: 'Admin User',
          role: 'admin',
        }

        ;(tokenStorage.get as any).mockReturnValue('valid-token')
        ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

        render(
          <MemoryRouter initialEntries={[path]}>
            <QueryClientProvider client={queryClient}>
              <AuthProvider>
                <ToastProvider>
                  <AppRoutes />
                </ToastProvider>
              </AuthProvider>
            </QueryClientProvider>
          </MemoryRouter>,
        )

        // Should NOT redirect to unauthorized
        await waitFor(
          () => {
            const unauthorizedText = screen.queryByText(/Access denied/i)
            expect(unauthorizedText).not.toBeInTheDocument()
          },
          { timeout: 3000 },
        )
      })

      it(`should block member from accessing ${name} (${path})`, async () => {
        const mockUser: User = {
          id: '2',
          email: 'member@example.com',
          full_name: 'Member User',
          role: 'member',
        }

        ;(tokenStorage.get as any).mockReturnValue('valid-token')
        ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

        render(
          <MemoryRouter initialEntries={[path]}>
            <QueryClientProvider client={queryClient}>
              <AuthProvider>
                <ToastProvider>
                  <AppRoutes />
                </ToastProvider>
              </AuthProvider>
            </QueryClientProvider>
          </MemoryRouter>,
        )

        // Should redirect to unauthorized page showing "Access denied"
        await waitFor(
          () => {
            expect(screen.getByText(/Access denied/i)).toBeInTheDocument()
          },
          { timeout: 3000 },
        )
      })

      it(`should block unauthenticated users from accessing ${name} (${path})`, async () => {
        ;(tokenStorage.get as any).mockReturnValue(null)

        render(
          <MemoryRouter initialEntries={[path]}>
            <QueryClientProvider client={queryClient}>
              <AuthProvider>
                <ToastProvider>
                  <AppRoutes />
                </ToastProvider>
              </AuthProvider>
            </QueryClientProvider>
          </MemoryRouter>,
        )

        // Should redirect to login page
        await waitFor(
          () => {
            expect(screen.getByText('Welcome back')).toBeInTheDocument()
          },
          { timeout: 3000 },
        )
      })
    })
  })

  describe('Template Management Routes - Access Control', () => {
    const templateRoutes = [
      { path: '/admin/templates', name: 'Template List' },
      { path: '/admin/templates/create', name: 'Create Template' },
      { path: '/admin/templates/123', name: 'Template Detail' },
      { path: '/admin/templates/123/edit', name: 'Edit Template' },
      { path: '/admin/templates/123/apply', name: 'Apply Template' },
    ]

    templateRoutes.forEach(({ path, name }) => {
      it(`should block member from accessing ${name} (${path})`, async () => {
        const mockUser: User = {
          id: '2',
          email: 'member@example.com',
          full_name: 'Member User',
          role: 'member',
        }

        ;(tokenStorage.get as any).mockReturnValue('valid-token')
        ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

        render(
          <MemoryRouter initialEntries={[path]}>
            <QueryClientProvider client={queryClient}>
              <AuthProvider>
                <ToastProvider>
                  <AppRoutes />
                </ToastProvider>
              </AuthProvider>
            </QueryClientProvider>
          </MemoryRouter>,
        )

        // Should redirect to unauthorized page
        await waitFor(
          () => {
            expect(screen.getByText(/Access denied/i)).toBeInTheDocument()
          },
          { timeout: 3000 },
        )
      })
    })
  })

  describe('Review Queue Routes - Access Control', () => {
    const reviewRoutes = [
      { path: '/admin/review-queue', name: 'Review Queue' },
      { path: '/admin/submissions/123/review', name: 'Review Submission' },
    ]

    reviewRoutes.forEach(({ path, name }) => {
      it(`should block member from accessing ${name} (${path})`, async () => {
        const mockUser: User = {
          id: '2',
          email: 'member@example.com',
          full_name: 'Member User',
          role: 'member',
        }

        ;(tokenStorage.get as any).mockReturnValue('valid-token')
        ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

        render(
          <MemoryRouter initialEntries={[path]}>
            <QueryClientProvider client={queryClient}>
              <AuthProvider>
                <ToastProvider>
                  <AppRoutes />
                </ToastProvider>
              </AuthProvider>
            </QueryClientProvider>
          </MemoryRouter>,
        )

        // Should redirect to unauthorized page
        await waitFor(
          () => {
            expect(screen.getByText(/Access denied/i)).toBeInTheDocument()
          },
          { timeout: 3000 },
        )
      })
    })
  })

  describe('Activity Reports Routes - Access Control', () => {
    it('should block member from accessing activity reports', async () => {
      const mockUser: User = {
        id: '2',
        email: 'member@example.com',
        full_name: 'Member User',
        role: 'member',
      }

      ;(tokenStorage.get as any).mockReturnValue('valid-token')
      ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

      render(
        <MemoryRouter initialEntries={['/admin/reports']}>
          <QueryClientProvider client={queryClient}>
            <AuthProvider>
              <ToastProvider>
                <AppRoutes />
              </ToastProvider>
            </AuthProvider>
          </QueryClientProvider>
        </MemoryRouter>,
      )

      // Should redirect to unauthorized page
      await waitFor(
        () => {
          expect(screen.getByText(/Access denied/i)).toBeInTheDocument()
        },
        { timeout: 3000 },
      )
    })
  })

  describe('Member Activity Routes - Access Control', () => {
    it('should allow member to access their activity pages', async () => {
      const mockUser: User = {
        id: '2',
        email: 'member@example.com',
        full_name: 'Member User',
        role: 'member',
      }

      ;(tokenStorage.get as any).mockReturnValue('valid-token')
      ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

      const memberRoutes = [
        '/member/activities',
        '/member/activities/123',
      ]

      for (const path of memberRoutes) {
        const { unmount } = render(
          <MemoryRouter initialEntries={[path]}>
            <QueryClientProvider client={queryClient}>
              <AuthProvider>
                <ToastProvider>
                  <AppRoutes />
                </ToastProvider>
              </AuthProvider>
            </QueryClientProvider>
          </MemoryRouter>,
        )

        // Should NOT redirect to unauthorized
        await waitFor(
          () => {
            const unauthorizedText = screen.queryByText(/Access denied/i)
            expect(unauthorizedText).not.toBeInTheDocument()
          },
          { timeout: 3000 },
        )

        unmount()
      }
    })

    it('should block admin from accessing member-only routes', async () => {
      const mockUser: User = {
        id: '1',
        email: 'admin@example.com',
        full_name: 'Admin User',
        role: 'admin',
      }

      ;(tokenStorage.get as any).mockReturnValue('valid-token')
      ;(authService.getCurrentUser as any).mockResolvedValue(mockUser)

      render(
        <MemoryRouter initialEntries={['/member/activities']}>
          <QueryClientProvider client={queryClient}>
            <AuthProvider>
              <ToastProvider>
                <AppRoutes />
              </ToastProvider>
            </AuthProvider>
          </QueryClientProvider>
        </MemoryRouter>,
      )

      // Should redirect to unauthorized page
      await waitFor(
        () => {
          expect(screen.getByText(/Access denied/i)).toBeInTheDocument()
        },
        { timeout: 3000 },
        )
    })
  })
})