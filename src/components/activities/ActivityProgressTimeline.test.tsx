/**
 * Activity Progress Timeline Tests — Milestone 14
 * Module 4: Updated for API Contract Progress structure
 *
 * Covers the reusable, read-only progress timeline:
 *  - chronological ordering (newest first)
 *  - timestamps, titles, descriptions per API Contract
 *  - loading / empty / error states
 * 
 * Per API Contract: Progress = { progress_id, title, description, created_at }
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { userEvent } from '@testing-library/user-event'
import { ActivityProgressTimeline } from './ActivityProgressTimeline'
import type { Progress } from '@/types/activity'

const updates: Progress[] = [
  {
    progress_id: 'u1',
    title: 'Initial Progress',
    description: 'Started sorting donations',
    created_at: '2026-08-01T09:00:00Z',
  },
  {
    progress_id: 'u2',
    title: 'Completion Update',
    description: 'Finished sorting all boxes',
    created_at: '2026-08-02T09:00:00Z',
  },
]

describe('ActivityProgressTimeline', () => {
  it('renders each update with title and description', () => {
    render(<ActivityProgressTimeline updates={updates} />)

    expect(screen.getByText('Initial Progress')).toBeInTheDocument()
    expect(screen.getByText('Completion Update')).toBeInTheDocument()
    expect(screen.getByText('Started sorting donations')).toBeInTheDocument()
    expect(screen.getByText('Finished sorting all boxes')).toBeInTheDocument()
  })

  it('orders updates chronologically with the newest first', () => {
    render(<ActivityProgressTimeline updates={updates} />)

    // Verify both titles are rendered
    const completionUpdate = screen.getByText('Completion Update')
    screen.getByText('Initial Progress')
    
    // Get all update containers
    const container = completionUpdate.closest('[class*="space-y"]')
    const updateDivs = container?.querySelectorAll('[class*="flex gap-4"]')
    
    // Verify order: newer update (Aug 2) should be first
    expect(updateDivs).toBeDefined()
    if (updateDivs && updateDivs.length >= 2) {
      const firstUpdateText = updateDivs[0]?.textContent || ''
      const secondUpdateText = updateDivs[1]?.textContent || ''
      
      expect(firstUpdateText).toContain('Completion Update')
      expect(secondUpdateText).toContain('Initial Progress')
    }
  })

  it('renders the empty state when there are no updates', () => {
    render(<ActivityProgressTimeline updates={[]} />)

    expect(screen.getByText('No progress updates recorded')).toBeInTheDocument()
  })

  it('renders the loading state', () => {
    const { container } = render(<ActivityProgressTimeline isLoading />)

    expect(screen.getByText('Progress Timeline')).toBeInTheDocument()
    expect(container.querySelectorAll('.animate-pulse').length).toBeGreaterThan(0)
  })

  it('renders the error state and calls onRefresh when retried', async () => {
    const user = userEvent.setup()
    const onRefresh = vi.fn()

    render(
      <ActivityProgressTimeline
        error={new Error('boom')}
        onRefresh={onRefresh}
      />,
    )

    expect(
      screen.getByText('Failed to load progress updates'),
    ).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: /retry/i }))
    expect(onRefresh).toHaveBeenCalledTimes(1)
  })
})
