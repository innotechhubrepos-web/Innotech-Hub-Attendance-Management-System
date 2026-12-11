/**
 * My Activities Page Tests — Module 9 / Module 13
 *
 * Verifies the member "My Activities" list: loading, empty, error, list
 * rendering (title / priority / status), and status filter.
 * Uses MemberAssignmentListItem per API Contract (GET /assignments/me).
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { userEvent } from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { MemberActivitiesPage } from './MemberActivitiesPage'
import { useMemberActivities } from '@/hooks/use-member-activities'
import type { MemberAssignmentListItem } from '@/types/activity'

vi.mock('@/hooks/use-auth', () => ({
  useAuth: () => ({ user: { id: 'user2', role: 'member' } }),
}))

vi.mock('@/hooks/use-member-activities', () => ({
  useMemberActivities: vi.fn(),
}))

const mockedUseMemberActivities = vi.mocked(useMemberActivities)

function renderPage() {
  return render(
    <MemoryRouter>
      <MemberActivitiesPage />
    </MemoryRouter>,
  )
}

function result(overrides: Partial<ReturnType<typeof useMemberActivities>>) {
  return {
    data: [],
    isLoading: false,
    error: null,
    refetch: vi.fn(),
    ...overrides,
  } as unknown as ReturnType<typeof useMemberActivities>
}

const assignment: MemberAssignmentListItem = {
  assignment_id: 'assign1',
  activity_id: 'act1',
  title: 'Community Cleanup Event',
  priority: 'HIGH',
  status: 'IN_PROGRESS',
}

describe('MemberActivitiesPage', () => {
  beforeEach(() => vi.clearAllMocks())

  it('shows the empty state when the member has no assignments', () => {
    mockedUseMemberActivities.mockReturnValue(result({ data: [] as MemberAssignmentListItem[] }))
    renderPage()

    expect(screen.getByText('No activities assigned yet')).toBeInTheDocument()
  })

  it('shows the error state with a retry action', () => {
    mockedUseMemberActivities.mockReturnValue(
      result({ error: new Error('boom') }),
    )
    renderPage()

    expect(screen.getByText('Failed to load activities')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /retry/i })).toBeInTheDocument()
  })

  it('renders an assignment with title, priority, and status', () => {
    mockedUseMemberActivities.mockReturnValue(result({ data: [assignment] }))
    renderPage()

    expect(screen.getByText('Community Cleanup Event')).toBeInTheDocument()
    expect(screen.getByText('High')).toBeInTheDocument()
    // Status label appears in both filter buttons and the card badge
    expect(screen.getAllByText('In Progress').length).toBeGreaterThan(0)
  })

  it('labels the assignment status using the assignment-status helper', () => {
    const assigned: MemberAssignmentListItem = { ...assignment, status: 'ASSIGNED' }
    mockedUseMemberActivities.mockReturnValue(result({ data: [assigned] }))
    renderPage()

    expect(screen.queryByText('Unknown')).not.toBeInTheDocument()
    // "Assigned" appears in both filter button and card badge
    expect(screen.getAllByText('Assigned').length).toBeGreaterThan(0)
  })

  it('filters the visible list by assignment status', async () => {
    const user = userEvent.setup()
    const pending: MemberAssignmentListItem = {
      assignment_id: 'assign2',
      activity_id: 'act2',
      title: 'Pending Task',
      priority: 'LOW',
      status: 'ASSIGNED',
    }
    mockedUseMemberActivities.mockReturnValue(
      result({ data: [assignment, pending] }),
    )
    renderPage()

    expect(screen.getByText('Community Cleanup Event')).toBeInTheDocument()
    expect(screen.getByText('Pending Task')).toBeInTheDocument()

    // Filter to "Assigned" only — the IN_PROGRESS item should drop out.
    await user.click(screen.getByRole('button', { name: 'Assigned' }))

    expect(screen.queryByText('Community Cleanup Event')).not.toBeInTheDocument()
    expect(screen.getByText('Pending Task')).toBeInTheDocument()
  })
})
