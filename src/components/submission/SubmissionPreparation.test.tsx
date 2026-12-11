/**
 * Submission Preparation Tests — Milestone 16
 *
 * Verifies basic submission validation (evidence + hours), the submit payload,
 * and the previous-administrator-remarks display on resubmission.
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { userEvent } from '@testing-library/user-event'
import { SubmissionPreparation } from './SubmissionPreparation'
import type { Assignment, Activity } from '@/types/activity'
import type { Evidence } from '@/types/evidence'

const activity = {
  id: 'act-1',
  title: 'Community Cleanup',
  description: 'Monthly cleanup',
  category: 'community_service',
  priority: 'high',
  status: 'PUBLISHED',
  created_by_name: 'Admin',
  created_date: '2026-07-15T00:00:00Z',
} as Activity

function assignment(overrides: Partial<Assignment> = {}): Assignment {
  return {
    id: 'assign-1',
    activity_id: 'act-1',
    assigned_to_user_id: 'user-2',
    assigned_to_name: 'Member User',
    assigned_by_user_id: 'user-1',
    assigned_by_name: 'Admin',
    status: 'completed',
    assigned_date: '2026-07-20T10:00:00Z',
    hours_estimated: 4,
    hours_completed: 4,
    ...overrides,
  } as Assignment
}

const evidence: Evidence[] = [
  {
    id: 'e1',
    local_id: 'l1',
    activity_id: 'act-1',
    file_type: 'photo',
    file_name: 'proof.jpg',
    file_size: 2048,
    mime_type: 'image/jpeg',
    upload_status: 'succeeded',
    created_at: '2026-08-01T10:00:00Z',
  },
]

describe('SubmissionPreparation', () => {
  it('blocks submission when there is no evidence', () => {
    render(
      <SubmissionPreparation
        assignment={assignment()}
        activity={activity}
        evidence={[]}
        onSubmit={vi.fn()}
        onCancel={vi.fn()}
      />,
    )
    expect(screen.getByText(/at least one evidence file is required/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /submit for review/i })).toBeDisabled()
  })

  it('allows submission when hours are not recorded', () => {
    render(
      <SubmissionPreparation
        assignment={assignment({ hours_completed: 0 })}
        activity={activity}
        evidence={evidence}
        onSubmit={vi.fn()}
        onCancel={vi.fn()}
      />,
    )
    expect(screen.getByText(/hours not recorded/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /submit for review/i })).toBeEnabled()
  })

  it('submits with the recorded hours when requirements are met', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn()
    render(
      <SubmissionPreparation
        assignment={assignment()}
        activity={activity}
        evidence={evidence}
        onSubmit={onSubmit}
        onCancel={vi.fn()}
      />,
    )
    const submit = screen.getByRole('button', { name: /submit for review/i })
    expect(submit).toBeEnabled()
    await user.click(submit)
    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({ hours_completed: 4 }),
    )
  })

  it('shows the previous administrator remarks on resubmission', () => {
    render(
      <SubmissionPreparation
        assignment={assignment({
          status: 'NEEDS_CHANGES',
          admin_remarks: 'Please include a wide-angle photo of the cleaned area.',
        })}
        activity={activity}
        evidence={evidence}
        onSubmit={vi.fn()}
        onCancel={vi.fn()}
      />,
    )
    expect(screen.getByText(/Changes Requested by Administrator/i)).toBeInTheDocument()
    expect(
      screen.getByText(/wide-angle photo of the cleaned area/i),
    ).toBeInTheDocument()
    expect(screen.getByText(/Review Before Resubmitting/i)).toBeInTheDocument()
  })
})
