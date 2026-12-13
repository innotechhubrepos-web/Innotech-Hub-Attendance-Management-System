/**
 * Tests for AssignmentDialog — Stage 5 D4
 *
 * Tests conflict detection (409 handling), pagination, search, selection persistence, and member loading.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AssignmentDialog } from './AssignmentDialog'
import * as useActivityManagement from '@/hooks/use-activity-management'
import * as useAssignmentMembersHook from '@/hooks/use-assignment-members'
import { AxiosError } from 'axios'

// Mock the hooks
vi.mock('@/hooks/use-activity-management', () => ({
  useAssignVolunteer: vi.fn(),
}))

vi.mock('@/hooks/use-assignment-members', () => ({
  useAssignmentMembers: vi.fn(),
}))

vi.mock('@/lib/api', () => ({
  isApiError: (error: any) => error instanceof AxiosError,
}))

vi.mock('@/lib/logger', () => ({
  logger: {
    error: vi.fn(),
  },
}))

const mockMembers = [
  { id: '1', full_name: 'Alice Johnson', email: 'alice@example.com' },
  { id: '2', full_name: 'Bob Smith', email: 'bob@example.com' },
  { id: '3', full_name: 'Charlie Brown', email: 'charlie@example.com' },
]

const createQueryClient = () =>
  new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  })

const renderDialog = (
  open = true,
  memberData: any = null,
  overrides: any = {},
) => {
  const queryClient = createQueryClient()
  
  const defaultMemberData = memberData || {
    items: mockMembers,
    pagination: {
      skip: 0,
      limit: 20,
      total_records: 3,
      total_pages: 1,
    },
  }
  
  return {
    ...render(
      <QueryClientProvider client={queryClient}>
        <AssignmentDialog
          activityId="activity-123"
          activityTitle="Stage Setup"
          open={open}
          onOpenChange={vi.fn()}
          {...overrides}
        />
      </QueryClientProvider>,
    ),
    queryClient,
  }
}

describe('AssignmentDialog', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders dialog with member list when open', () => {
    const mockMutate = vi.fn()
    vi.mocked(useActivityManagement.useAssignVolunteer).mockReturnValue({
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    } as any)
    
    vi.mocked(useAssignmentMembersHook.useAssignmentMembers).mockReturnValue({
      data: {
        items: mockMembers,
        pagination: { skip: 0, limit: 20, total_records: 3, total_pages: 1 },
      },
      isLoading: false,
      error: null,
    } as any)

    renderDialog()

    expect(screen.getByText('Assign Members')).toBeInTheDocument()
    expect(screen.getByText(/Alice Johnson/)).toBeInTheDocument()
    expect(screen.getByText(/Bob Smith/)).toBeInTheDocument()
  })

  it('does not render dialog when closed', () => {
    const mockMutate = vi.fn()
    vi.mocked(useActivityManagement.useAssignVolunteer).mockReturnValue({
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    } as any)
    
    vi.mocked(useAssignmentMembersHook.useAssignmentMembers).mockReturnValue({
      data: { items: mockMembers, pagination: null },
      isLoading: false,
      error: null,
    } as any)

    renderDialog(false)

    expect(screen.queryByText('Assign Members')).not.toBeInTheDocument()
  })

  it('displays loading state', () => {
    const mockMutate = vi.fn()
    vi.mocked(useActivityManagement.useAssignVolunteer).mockReturnValue({
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    } as any)
    
    vi.mocked(useAssignmentMembersHook.useAssignmentMembers).mockReturnValue({
      data: null,
      isLoading: true,
      error: null,
    } as any)

    renderDialog()

    expect(screen.getByText('Loading members...')).toBeInTheDocument()
  })

  it('displays member load error', () => {
    const mockMutate = vi.fn()
    vi.mocked(useActivityManagement.useAssignVolunteer).mockReturnValue({
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    } as any)
    
    const mockError = new Error('Failed to load')
    vi.mocked(useAssignmentMembersHook.useAssignmentMembers).mockReturnValue({
      data: null,
      isLoading: false,
      error: mockError,
    } as any)

    renderDialog()

    expect(screen.getByText(/Failed to load members/)).toBeInTheDocument()
  })

  it('allows selecting and deselecting members', async () => {
    const user = userEvent.setup()
    const mockMutate = vi.fn()
    vi.mocked(useActivityManagement.useAssignVolunteer).mockReturnValue({
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    } as any)
    
    vi.mocked(useAssignmentMembersHook.useAssignmentMembers).mockReturnValue({
      data: {
        items: mockMembers,
        pagination: { skip: 0, limit: 20, total_records: 3, total_pages: 1 },
      },
      isLoading: false,
      error: null,
    } as any)

    renderDialog()

    const checkboxes = screen.getAllByRole('checkbox')
    await user.click(checkboxes[0])

    expect(screen.getByText(/1 member selected/)).toBeInTheDocument()

    await user.click(checkboxes[0])
    expect(screen.queryByText(/1 member selected/)).not.toBeInTheDocument()
  })

  it('displays empty state when no members found', () => {
    const mockMutate = vi.fn()
    vi.mocked(useActivityManagement.useAssignVolunteer).mockReturnValue({
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    } as any)
    
    vi.mocked(useAssignmentMembersHook.useAssignmentMembers).mockReturnValue({
      data: {
        items: [],
        pagination: { skip: 0, limit: 20, total_records: 0, total_pages: 1 },
      },
      isLoading: false,
      error: null,
    } as any)

    renderDialog()

    expect(screen.getByText(/No members found/)).toBeInTheDocument()
  })

  it('displays pagination controls when multiple pages exist', () => {
    const mockMutate = vi.fn()
    vi.mocked(useActivityManagement.useAssignVolunteer).mockReturnValue({
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    } as any)
    
    vi.mocked(useAssignmentMembersHook.useAssignmentMembers).mockReturnValue({
      data: {
        items: mockMembers,
        pagination: { skip: 0, limit: 20, total_records: 50, total_pages: 3 },
      },
      isLoading: false,
      error: null,
    } as any)

    renderDialog()

    expect(screen.getByText(/Page 1 of 3/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Next/ })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Previous/ })).toBeInTheDocument()
  })

  it('maintains selection across pages', async () => {
    const user = userEvent.setup()
    const mockMutate = vi.fn()
    vi.mocked(useActivityManagement.useAssignVolunteer).mockReturnValue({
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    } as any)
    
    // Start with page 1
    vi.mocked(useAssignmentMembersHook.useAssignmentMembers).mockReturnValue({
      data: {
        items: mockMembers.slice(0, 1),
        pagination: { skip: 0, limit: 1, total_records: 3, total_pages: 3 },
      },
      isLoading: false,
      error: null,
    } as any)

    renderDialog()

    const checkbox = screen.getByRole('checkbox')
    await user.click(checkbox)

    expect(screen.getByText(/1 member selected/)).toBeInTheDocument()

    // Update mock for page 2 (but selection should persist)
    vi.mocked(useAssignmentMembersHook.useAssignmentMembers).mockReturnValue({
      data: {
        items: mockMembers.slice(1, 2),
        pagination: { skip: 1, limit: 1, total_records: 3, total_pages: 3 },
      },
      isLoading: false,
      error: null,
    } as any)

    const nextButton = screen.getByRole('button', { name: /Next/ })
    await user.click(nextButton)

    // Selection count should still be 1
    expect(screen.getByText(/1 member selected/)).toBeInTheDocument()
  })

  it('displays conflict error with member names when 409 is returned', async () => {
    const user = userEvent.setup()
    const mockMutate = vi.fn().mockRejectedValueOnce(
      new AxiosError('Conflict', '409', undefined, undefined, {
        status: 409,
        data: {
          detail: {
            code: 'ACTIVE_ASSIGNMENT_EXISTS',
            message: 'Cannot assign: member(s) have active assignments',
            member_ids: ['1', '2'],
          },
        },
      } as any),
    )

    vi.mocked(useActivityManagement.useAssignVolunteer).mockReturnValue({
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    } as any)
    
    vi.mocked(useAssignmentMembersHook.useAssignmentMembers).mockReturnValue({
      data: {
        items: mockMembers,
        pagination: { skip: 0, limit: 20, total_records: 3, total_pages: 1 },
      },
      isLoading: false,
      error: null,
    } as any)

    renderDialog()

    const checkboxes = screen.getAllByRole('checkbox')
    await user.click(checkboxes[0])
    await user.click(checkboxes[1])

    const assignButton = screen.getByRole('button', { name: /Assign/ })
    await user.click(assignButton)

    await waitFor(() => {
      expect(screen.getByText(/Cannot assign/)).toBeInTheDocument()
    })

    // Check error message contains the conflict member names
    const errorSection = screen.getByText(/Cannot assign/).closest('div')
    expect(errorSection).toHaveTextContent('Alice Johnson')
    expect(errorSection).toHaveTextContent('Bob Smith')
  })

  it('allows retry after conflict error', async () => {
    const user = userEvent.setup()
    const mockMutate = vi.fn()
      .mockRejectedValueOnce(
        new AxiosError('Conflict', '409', undefined, undefined, {
          status: 409,
          data: {
            detail: {
              code: 'ACTIVE_ASSIGNMENT_EXISTS',
              message: 'Cannot assign',
              member_ids: ['1'],
            },
          },
        } as any),
      )
      .mockResolvedValueOnce({ success: true })

    vi.mocked(useActivityManagement.useAssignVolunteer).mockReturnValue({
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    } as any)
    
    vi.mocked(useAssignmentMembersHook.useAssignmentMembers).mockReturnValue({
      data: {
        items: mockMembers,
        pagination: { skip: 0, limit: 20, total_records: 3, total_pages: 1 },
      },
      isLoading: false,
      error: null,
    } as any)

    renderDialog()

    const checkboxes = screen.getAllByRole('checkbox')
    await user.click(checkboxes[0]) // Select Alice
    await user.click(checkboxes[1]) // Select Bob

    let assignButton = screen.getByRole('button', { name: /Assign/ })
    await user.click(assignButton)

    await waitFor(() => {
      expect(screen.getByText(/Cannot assign/)).toBeInTheDocument()
    })

    // Deselect conflicted member and select different one
    await user.click(checkboxes[0]) // Deselect Alice (conflicted)
    await user.click(checkboxes[2]) // Select Charlie

    assignButton = screen.getByRole('button', { name: /Assign/ })
    await user.click(assignButton)

    await waitFor(() => {
      expect(mockMutate).toHaveBeenCalledTimes(2)
    })
  })

  it('displays search results when searching', async () => {
    const user = userEvent.setup()
    const mockMutate = vi.fn()
    vi.mocked(useActivityManagement.useAssignVolunteer).mockReturnValue({
      mutateAsync: mockMutate,
      isPending: false,
      isError: false,
      error: null,
    } as any)
    
    // Initial load
    let callCount = 0
    vi.mocked(useAssignmentMembersHook.useAssignmentMembers).mockImplementation(
      (activityId, page, limit, search) => {
        callCount++
        
        if (search === 'alice') {
          return {
            data: {
              items: [mockMembers[0]],
              pagination: { skip: 0, limit: 20, total_records: 1, total_pages: 1 },
            },
            isLoading: false,
            error: null,
          } as any
        }
        
        return {
          data: {
            items: mockMembers,
            pagination: { skip: 0, limit: 20, total_records: 3, total_pages: 1 },
          },
          isLoading: false,
          error: null,
        } as any
      }
    )

    renderDialog()

    const searchInput = screen.getByPlaceholderText(/Search by name or email/)
    await user.type(searchInput, 'alice')

    await waitFor(() => {
      expect(vi.mocked(useAssignmentMembersHook.useAssignmentMembers)).toHaveBeenCalledWith(
        'activity-123',
        1,
        20,
        'alice'
      )
    })
  })
})
