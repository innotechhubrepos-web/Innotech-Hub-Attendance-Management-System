import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { BulkAssignmentDialog } from './BulkAssignmentDialog'

const mutateAsync = vi.fn()
const mutationState = { isPending: false, isError: false, error: null as unknown }

vi.mock('@/hooks/use-activity-management', () => ({
  useAssignMultiple: () => ({
    mutateAsync,
    get isPending() {
      return mutationState.isPending
    },
    get isError() {
      return mutationState.isError
    },
    get error() {
      return mutationState.error
    },
  }),
}))

const members = [
  { id: 'u1', name: 'Alice Smith', email: 'alice@x.c' },
  { id: 'u2', name: 'Bob Jones', email: 'bob@x.c' },
  { id: 'u3', name: 'Carla Alvarez', email: 'carla@x.c' },
]

function setup(over: Partial<React.ComponentProps<typeof BulkAssignmentDialog>> = {}) {
  const onClose = vi.fn()
  const onSuccess = vi.fn()
  render(
    <BulkAssignmentDialog
      activityId="a1"
      activityTitle="Cleanup"
      existingAssignments={[]}
      availableMembers={members}
      onClose={onClose}
      onSuccess={onSuccess}
      {...over}
    />,
  )
  return { onClose, onSuccess }
}

describe('BulkAssignmentDialog', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mutationState.isPending = false
    mutationState.isError = false
    mutationState.error = null
  })

  it('has dialog semantics with an accessible name', () => {
    setup()
    expect(screen.getByRole('dialog')).toHaveAttribute('aria-modal', 'true')
    expect(screen.getByRole('dialog')).toHaveAccessibleName(/assign members to cleanup/i)
  })

  it('excludes already-assigned members from the eligible list', () => {
    setup({
      existingAssignments: [{ assigned_to_user_id: 'u1' } as never],
    })
    expect(screen.queryByText('Alice Smith')).not.toBeInTheDocument()
    expect(screen.getByText('Bob Jones')).toBeInTheDocument()
    expect(screen.getByText(/1 member already assigned/i)).toBeInTheDocument()
  })

  it('assigns a single selected member and reports success', async () => {
    // Individual assignment = a one-member bulk selection.
    const user = userEvent.setup()
    mutateAsync.mockResolvedValue({ created: [{ id: 'as1' }], failed: [], errors: [] })
    const { onSuccess } = setup()

    await user.click(screen.getByLabelText(/Bob Jones/i))
    await user.click(screen.getByRole('button', { name: /next/i }))
    await user.click(screen.getByRole('button', { name: /confirm assignment/i }))

    await waitFor(() => expect(mutateAsync).toHaveBeenCalledWith({ user_ids: ['u2'] }))
    await waitFor(() => expect(onSuccess).toHaveBeenCalledTimes(1))
  })

  it('surfaces a per-member conflict reason and keeps the failed member selected for retry', async () => {
    const user = userEvent.setup()
    // Alice assigned; Bob rejected with a backend conflict reason.
    mutateAsync.mockResolvedValue({
      created: [{ id: 'as1' }],
      failed: ['u2'],
      errors: [{ user_id: 'u2', reason: 'Member is already assigned to this activity.' }],
    })
    const { onSuccess } = setup()

    await user.click(screen.getByLabelText(/Alice Smith/i))
    await user.click(screen.getByLabelText(/Bob Jones/i))
    await user.click(screen.getByRole('button', { name: /next/i }))
    await user.click(screen.getByRole('button', { name: /confirm assignment/i }))

    // The backend-provided reason is shown, and a total success is NOT reported.
    expect(await screen.findByText(/already assigned to this activity/i)).toBeInTheDocument()
    expect(screen.getByText(/1 assigned\. 1 could not be assigned/i)).toBeInTheDocument()
    expect(onSuccess).not.toHaveBeenCalled()

    // Only the failed member remains, offered for retry.
    expect(screen.getByRole('button', { name: /retry 1/i })).toBeInTheDocument()
  })

  it('shows a total-failure banner when the request itself errors', () => {
    mutationState.isError = true
    mutationState.error = { code: 'HTTP_ERROR', message: 'Server unavailable', status: 500 }
    setup()
    expect(screen.getByText('Server unavailable')).toBeInTheDocument()
  })

  it('disables Next until at least one member is selected', async () => {
    setup()
    expect(screen.getByRole('button', { name: /^next$/i })).toBeDisabled()
  })
})
