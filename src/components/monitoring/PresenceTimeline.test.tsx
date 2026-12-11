import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { userEvent } from '@testing-library/user-event'
import { PresenceTimeline } from './PresenceTimeline'
import type { TimelineEvent } from '@/types/monitoring'

describe('PresenceTimeline', () => {
  const mockEvents: TimelineEvent[] = [
    {
      id: 'evt1',
      event_type: 'checked_in',
      user_id: 'user1',
      user_name: 'John Doe',
      timestamp: '2024-01-15T10:00:00Z',
      message: 'User checked in at event location',
    },
    {
      id: 'evt2',
      event_type: 'left_boundary',
      user_id: 'user1',
      user_name: 'John Doe',
      timestamp: '2024-01-15T10:15:00Z',
      message: 'User left the event boundary',
      duration_seconds: 900,
    },
    {
      id: 'evt3',
      event_type: 'returned_boundary',
      user_id: 'user1',
      user_name: 'John Doe',
      timestamp: '2024-01-15T10:25:00Z',
      message: 'User returned to event boundary',
    },
  ]

  it('renders all events when no limit', () => {
    render(<PresenceTimeline events={mockEvents} />)

    expect(screen.getByText('Checked In')).toBeInTheDocument()
    expect(screen.getByText('Left Boundary')).toBeInTheDocument()
    expect(screen.getByText('Returned')).toBeInTheDocument()
  })

  it('sorts events chronologically with newest first', () => {
    render(<PresenceTimeline events={mockEvents} />)

    const eventLabels = screen.getAllByText(/Checked In|Left Boundary|Returned/)
    // Events should be displayed newest first (reversed order)
    expect(eventLabels[0]).toHaveTextContent('Returned')
  })

  it('displays event messages', () => {
    render(<PresenceTimeline events={mockEvents} />)

    expect(screen.getByText('User checked in at event location')).toBeInTheDocument()
    expect(screen.getByText('User left the event boundary')).toBeInTheDocument()
    expect(screen.getByText('User returned to event boundary')).toBeInTheDocument()
  })

  it('displays user name for each event', () => {
    render(<PresenceTimeline events={mockEvents} />)

    const userNames = screen.getAllByText('John Doe')
    expect(userNames.length).toBeGreaterThan(0)
  })

  it('displays duration when provided', () => {
    render(<PresenceTimeline events={mockEvents} />)

    expect(screen.getByText(/Duration: 15m 0s/)).toBeInTheDocument()
  })

  it('respects maxItems limit when showLoadMore is true', () => {
    const manyEvents = Array.from({ length: 20 }, (_, i) => ({
      id: `evt${i}`,
      event_type: 'checked_in' as const,
      user_id: `user${i}`,
      timestamp: new Date(Date.now() - i * 1000).toISOString(),
      message: `Event ${i}`,
    }))

    render(<PresenceTimeline events={manyEvents} maxItems={5} showLoadMore={true} />)

    const eventTexts = screen.getAllByText(/Event \d+/)
    expect(eventTexts.length).toBeLessThanOrEqual(5)
  })

  it('shows empty state when no events', () => {
    render(<PresenceTimeline events={[]} />)

    expect(screen.getByText('No timeline events yet.')).toBeInTheDocument()
  })

  it('shows load more button when showLoadMore is true and limit exceeded', () => {
    const manyEvents = Array.from({ length: 20 }, (_, i) => ({
      id: `evt${i}`,
      event_type: 'checked_in' as const,
      user_id: `user${i}`,
      timestamp: new Date(Date.now() - i * 1000).toISOString(),
      message: `Event ${i}`,
    }))

    render(<PresenceTimeline events={manyEvents} maxItems={5} showLoadMore={true} />)

    const loadMoreButton = screen.getByRole('button')
    expect(loadMoreButton).toBeInTheDocument()
    expect(loadMoreButton.textContent).toContain('Show older events')
  })

  it('calls onLoadMore when load more button is clicked', async () => {
    const user = userEvent.setup()
    const onLoadMore = vi.fn()
    const manyEvents = Array.from({ length: 20 }, (_, i) => ({
      id: `evt${i}`,
      event_type: 'checked_in' as const,
      user_id: `user${i}`,
      timestamp: new Date(Date.now() - i * 1000).toISOString(),
      message: `Event ${i}`,
    }))

    render(<PresenceTimeline events={manyEvents} maxItems={5} showLoadMore={true} onLoadMore={onLoadMore} />)

    const loadMoreButton = screen.getByRole('button')
    await user.click(loadMoreButton)

    expect(onLoadMore).toHaveBeenCalled()
  })

  it('disables load more button when isLoading is true', () => {
    const manyEvents = Array.from({ length: 20 }, (_, i) => ({
      id: `evt${i}`,
      event_type: 'checked_in' as const,
      user_id: `user${i}`,
      timestamp: new Date(Date.now() - i * 1000).toISOString(),
      message: `Event ${i}`,
    }))

    render(<PresenceTimeline events={manyEvents} maxItems={5} showLoadMore={true} isLoading={true} />)

    const loadMoreButton = screen.getByRole('button')
    expect(loadMoreButton).toBeDisabled()
  })

  it('displays different event types correctly', () => {
    const eventTypes = [
      { type: 'checked_in' as const, label: 'Checked In' },
      { type: 'left_boundary' as const, label: 'Left Boundary' },
      { type: 'returned_boundary' as const, label: 'Returned' },
      { type: 'check_out' as const, label: 'Checked Out' },
      { type: 'system_message' as const, label: 'System Message' },
      { type: 'admin_remark' as const, label: 'Admin Remark' },
    ]

    const events: TimelineEvent[] = eventTypes.map((et, i) => ({
      id: `evt${i}`,
      event_type: et.type,
      user_id: 'user1',
      timestamp: new Date(Date.now() - i * 1000).toISOString(),
      message: `${et.label} message`,
    }))

    render(<PresenceTimeline events={events} />)

    eventTypes.forEach((et) => {
      expect(screen.getByText(et.label)).toBeInTheDocument()
    })
  })

  it('handles events without user_name', () => {
    const eventWithoutName: TimelineEvent = {
      id: 'evt1',
      event_type: 'system_message',
      user_id: 'system',
      timestamp: '2024-01-15T10:00:00Z',
      message: 'System maintenance completed',
    }

    render(<PresenceTimeline events={[eventWithoutName]} />)

    expect(screen.getByText('System maintenance completed')).toBeInTheDocument()
  })

  it('handles timeline with single event', () => {
    const singleEvent = [mockEvents[0]]

    render(<PresenceTimeline events={singleEvent} />)

    expect(screen.getByText('Checked In')).toBeInTheDocument()
    expect(screen.getByText('User checked in at event location')).toBeInTheDocument()
  })
})
