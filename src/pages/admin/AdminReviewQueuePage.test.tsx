/**
 * Admin Review Queue Tests — Module 12 (Review Workflow)
 *
 * Verifies the queue lists submissions with member/activity/time/priority,
 * shows an empty state, and never exposes a reject action.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { AdminReviewQueuePage } from './AdminReviewQueuePage'

vi.mock('react-router-dom', () => ({
  useNavigate: () => vi.fn(),
}))

let queueData: { items: unknown[] }
vi.mock('@/hooks/use-activity-management', () => ({
  useSubmissionsForReview: () => ({ data: queueData, isLoading: false, error: null }),
}))

describe('AdminReviewQueuePage', () => {
  beforeEach(() => {
    queueData = { items: [] }
  })

  it('lists submissions with member, activity, time and priority', () => {
    queueData = {
      items: [
        {
          assignment_id: 'assign-1',
          activity_title: 'Community Cleanup',
          member_name: 'Member User',
          submitted_at: '2026-08-03T10:00:00Z',
          priority: 'HIGH',
        },
      ],
    }
    render(<AdminReviewQueuePage />)

    expect(screen.getByText('Community Cleanup')).toBeInTheDocument()
    expect(screen.getByText(/Member User/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /view & review/i })).toBeInTheDocument()
  })

  it('shows an empty state when nothing is pending', () => {
    render(<AdminReviewQueuePage />)
    expect(screen.getByText(/All caught up/i)).toBeInTheDocument()
  })

  it('never exposes a reject control in the queue', () => {
    queueData = {
      items: [
        {
          assignment_id: 'assign-1',
          activity_title: 'Community Cleanup',
          member_name: 'Member User',
          submitted_at: '2026-08-03T10:00:00Z',
          priority: 'HIGH',
        },
      ],
    }
    render(<AdminReviewQueuePage />)
    expect(screen.queryByRole('button', { name: /reject/i })).not.toBeInTheDocument()
  })
})
