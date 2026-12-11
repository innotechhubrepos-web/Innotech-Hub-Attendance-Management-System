import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { BrowserRouter } from 'react-router-dom'
import { QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from '@/contexts/AuthContext'
import { queryClient } from '@/lib/query-client'
import { LoginPage } from './LoginPage'
import { vi } from 'vitest'

// Mock the useLogin hook
vi.mock('@/hooks/use-login', () => ({
  useLogin: () => ({
    mutate: vi.fn(),
    isPending: false,
    isError: false,
    error: null,
  }),
}))

describe('LoginPage Validation', () => {
  function renderLoginPage() {
    return render(
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <AuthProvider>
            <LoginPage />
          </AuthProvider>
        </BrowserRouter>
      </QueryClientProvider>,
    )
  }

  it('should render the login form', () => {
    renderLoginPage()
    expect(screen.getByText('Welcome back')).toBeInTheDocument()
    expect(screen.getByLabelText('Email')).toBeInTheDocument()
    expect(screen.getByLabelText('Password')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /sign in/i })).toBeInTheDocument()
  })

  it('should show validation errors when submitting empty form', async () => {
    const user = userEvent.setup()
    renderLoginPage()

    // Click submit button without filling in fields
    const submitButton = screen.getByRole('button', { name: /sign in/i })
    await user.click(submitButton)

    // Wait for validation errors to appear
    await waitFor(() => {
      expect(screen.getByText('Email is required.')).toBeInTheDocument()
      expect(screen.getByText('Password is required.')).toBeInTheDocument()
    })
  })

  it('should show email validation error for invalid email', async () => {
    const user = userEvent.setup()
    renderLoginPage()

    // Fill in invalid email and submit
    await user.type(screen.getByLabelText('Email'), 'invalid-email')
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    // Wait for validation error
    await waitFor(() => {
      expect(screen.getByText('Enter a valid email address.')).toBeInTheDocument()
    })
  })
})
