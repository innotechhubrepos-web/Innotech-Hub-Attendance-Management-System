/**
 * Admin Activity Review Page Tests — Milestone 16
 *
 * Verifies the review workflow: two outcomes only (Verify / Needs Changes) with
 * NO REJECTED control, mandatory remarks, admin completion remark on verify,
 * surfaced backend errors, and the read-only verified state.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { userEvent } from '@testing-library/user-event'
import { AdminActivityReviewPage } from './AdminActivityReviewPage'

const mockNavigate = vi.fn()
vi.mock('react-router-dom', () => ({
  useParams: () => ({ assignmentId: 'assign-1' }),
  useNavigate: () => mockNavigate,
}))

// Mutable holders so each test can shape the data.
let assignmentData: Record<string, unknown>
const mockReviewMutateAsync = vi.fn()
const mockVerifyMutateAsync = vi.fn()

vi.mock('@/hooks/use-member-assignments', () => ({
  useMemberAssignment: () => ({ data: assignmentData, isLoading: false, error: null }),
}))

vi.mock('@/hooks/use-activity-management', () => ({
  useActivity: () => ({
    data: {
      id: 'act-1',
      title: 'Community Cleanup',
      category: 'community_service',
      priority: 'high',
      estimated_hours: 4,
    },
    isLoading: false,
  }),
  useAssignmentReviews: () => ({ data: [], isLoading: false, error: null }),
  useReviewSubmission: () => ({ mutateAsync: mockReviewMutateAsync, isPending: false }),
  useVerifyReview: () => ({ mutateAsync: mockVerifyMutateAsync, isPending: false }),
}))

vi.mock('@/hooks/use-evidence-upload', () => ({
  useEvidenceGalleryQuery: () => ({ data: [], isLoading: false, error: null }),
}))

function pendingAssignment() {
  return {
    id: 'assign-1',
    activity_id: 'act-1',
    assigned_to_name: 'Member User',
    status: 'UNDER_REVIEW',
    submission_date: '2026-08-01T10:00:00Z',
    hours_completed: 4,
    hours_estimated: 4,
  }
}

describe('AdminActivityReviewPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockReviewMutateAsync.mockResolvedValue({})
    mockVerifyMutateAsync.mockResolvedValue({})
    assignmentData = pendingAssignment()
  })

  it('offers Verify and Needs Changes but never a Reject control', () => {
    render(<AdminActivityReviewPage />)
    expect(screen.getByRole('button', { name: /verify/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /needs changes/i })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /reject/i })).not.toBeInTheDocument()
    expect(screen.queryByText(/reject/i)).not.toBeInTheDocument()
  })

  it('requires a remark before the review can be submitted', async () => {
    const user = userEvent.setup()
    render(<AdminActivityReviewPage />)

    await user.click(screen.getByRole('button', { name: /verify/i }))
    expect(screen.getByRole('button', { name: /submit review/i })).toBeDisabled()

    await user.type(screen.getByLabelText(/completion remark/i), 'Great work, verified.')
    expect(screen.getByRole('button', { name: /submit review/i })).toBeEnabled()
  })

  it('verifies with the administrator completion remark', async () => {
    const user = userEvent.setup()
    render(<AdminActivityReviewPage />)

    await user.click(screen.getByRole('button', { name: /verify/i }))
    await user.type(screen.getByLabelText(/completion remark/i), 'All good.')
    await user.click(screen.getByRole('button', { name: /submit review/i }))
    await user.click(screen.getByRole('button', { name: /confirm verify/i }))

    expect(mockVerifyMutateAsync).toHaveBeenCalledWith({
      assignmentId: 'assign-1',
      payload: { remarks: 'All good.' },
    })
    expect(mockReviewMutateAsync).not.toHaveBeenCalled()
    expect(mockNavigate).toHaveBeenCalledWith('/admin/review-queue')
  })

  it('sends a needs_revision review (not rejected)', async () => {
    const user = userEvent.setup()
    render(<AdminActivityReviewPage />)

    await user.click(screen.getByRole('button', { name: /needs changes/i }))
    await user.type(screen.getByLabelText(/remarks/i), 'Please add a wide-angle photo.')
    await user.click(screen.getByRole('button', { name: /submit review/i }))
    await user.click(screen.getByRole('button', { name: /confirm changes/i }))

    expect(mockReviewMutateAsync).toHaveBeenCalledWith({
      assignmentId: 'assign-1',
      payload: { remarks: 'Please add a wide-angle photo.' },
    })
  })

  it('surfaces a backend error and keeps the form open', async () => {
    const user = userEvent.setup()
    mockVerifyMutateAsync.mockRejectedValueOnce(new Error('Submission already reviewed'))
    render(<AdminActivityReviewPage />)

    await user.click(screen.getByRole('button', { name: /verify/i }))
    await user.type(screen.getByLabelText(/completion remark/i), 'Verify please.')
    await user.click(screen.getByRole('button', { name: /submit review/i }))
    await user.click(screen.getByRole('button', { name: /confirm verify/i }))

    expect(await screen.findByText('Submission already reviewed')).toBeInTheDocument()
    expect(mockNavigate).not.toHaveBeenCalled()
  })

  it('shows a read-only verified state with no review form', () => {
    assignmentData = {
      ...pendingAssignment(),
      status: 'VERIFIED',
      verified_by_name: 'Admin User',
      verified_date: '2026-08-02T10:00:00Z',
      admin_remarks: 'Nicely done.',
    }
    render(<AdminActivityReviewPage />)

    expect(screen.getByText(/Verified & Complete/i)).toBeInTheDocument()
    expect(screen.queryByText('Your Review')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /submit review/i })).not.toBeInTheDocument()
  })
})
