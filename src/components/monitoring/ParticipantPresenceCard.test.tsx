import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { userEvent } from '@testing-library/user-event'
import { ParticipantPresenceCard } from './ParticipantPresenceCard'
import type { ParticipantPresence } from '@/types/monitoring'

describe('ParticipantPresenceCard', () => {
  const mockPresence: ParticipantPresence = {
    user_id: 'user1',
    user_name: 'John Doe',
    status: 'present',
    check_in_time: '2024-01-15T10:00:00Z',
    is_verified: true,
    warning_level: 'none',
  }

  it('renders participant name and ID', () => {
    render(<ParticipantPresenceCard presence={mockPresence} />)

    expect(screen.getByText('John Doe')).toBeInTheDocument()
    expect(screen.getByText(/user1/)).toBeInTheDocument()
  })

  it('displays presence status badge', () => {
    render(<ParticipantPresenceCard presence={mockPresence} />)

    expect(screen.getByText('Present')).toBeInTheDocument()
  })

  it('shows verification icon when verified', () => {
    render(<ParticipantPresenceCard presence={mockPresence} />)

    const verifiedIcon = screen.getByTitle('Verified')
    expect(verifiedIcon).toBeInTheDocument()
  })

  it('displays check-in time', () => {
    render(<ParticipantPresenceCard presence={mockPresence} />)

    expect(screen.getByText(/Check-In/i)).toBeInTheDocument()
  })

  it('displays duration when provided', () => {
    const presenceWithDuration = { ...mockPresence, duration_seconds: 1800 }
    render(<ParticipantPresenceCard presence={presenceWithDuration} />)

    expect(screen.getByText(/Duration/i)).toBeInTheDocument()
    expect(screen.getByText(/30m/)).toBeInTheDocument()
  })

  it('displays last location time when provided', () => {
    const presenceWithLocation = { ...mockPresence, last_location_time: '2024-01-15T10:15:00Z' }
    render(<ParticipantPresenceCard presence={presenceWithLocation} />)

    expect(screen.getByText(/Last Location Update/i)).toBeInTheDocument()
  })

  it('displays warning icon for away_warning level', () => {
    const presenceWithWarning = { ...mockPresence, warning_level: 'away_warning' as const }
    render(<ParticipantPresenceCard presence={presenceWithWarning} />)

    const warningIcon = screen.getByTitle('Away Warning')
    expect(warningIcon).toBeInTheDocument()
  })

  it('displays warning message when warning level is not none', () => {
    const presenceWithWarning = { ...mockPresence, warning_level: 'away_warning' as const, remark: 'User left temporarily' }
    render(<ParticipantPresenceCard presence={presenceWithWarning} />)

    expect(screen.getByText(/Away Warning/)).toBeInTheDocument()
    expect(screen.getByText('User left temporarily')).toBeInTheDocument()
  })

  it('displays remark as blue box when no warning', () => {
    const presenceWithRemark = { ...mockPresence, remark: 'Note' }
    render(<ParticipantPresenceCard presence={presenceWithRemark} />)

    expect(screen.getByText('Note')).toBeInTheDocument()
  })

  it('shows action button when showAction is true', () => {
    const onAction = vi.fn()
    render(<ParticipantPresenceCard presence={mockPresence} showAction={true} onAction={onAction} />)

    expect(screen.getByRole('button', { name: /Complete Attendance/i })).toBeInTheDocument()
  })

  it('does not show action button when showAction is false', () => {
    render(<ParticipantPresenceCard presence={mockPresence} showAction={false} />)

    expect(screen.queryByRole('button', { name: /Complete Attendance/i })).not.toBeInTheDocument()
  })

  it('calls onAction when button is clicked', async () => {
    const user = userEvent.setup()
    const onAction = vi.fn()

    render(<ParticipantPresenceCard presence={mockPresence} showAction={true} onAction={onAction} />)

    const button = screen.getByRole('button', { name: /Complete Attendance/i })
    await user.click(button)

    expect(onAction).toHaveBeenCalledWith(mockPresence)
  })

  it('disables action button when isLoading is true', () => {
    const onAction = vi.fn()
    render(<ParticipantPresenceCard presence={mockPresence} showAction={true} onAction={onAction} isLoading={true} />)

    const button = screen.getByRole('button', { name: /Complete Attendance/i })
    expect(button).toBeDisabled()
  })

  it('displays temporarily_absent status', () => {
    const presenceAbsent = { ...mockPresence, status: 'temporarily_absent' as const }
    render(<ParticipantPresenceCard presence={presenceAbsent} />)

    expect(screen.getByText('Temporarily Absent')).toBeInTheDocument()
  })

  it('displays left status', () => {
    const presenceLeft = { ...mockPresence, status: 'left' as const }
    render(<ParticipantPresenceCard presence={presenceLeft} />)

    expect(screen.getByText('Left')).toBeInTheDocument()
  })

  it('handles extended_absence warning level', () => {
    const presenceExtendedAbsence = {
      ...mockPresence,
      warning_level: 'extended_absence' as const,
      remark: 'User has been absent for too long',
    }
    render(<ParticipantPresenceCard presence={presenceExtendedAbsence} />)

    expect(screen.getByText(/Extended Absence/)).toBeInTheDocument()
    expect(screen.getByText('User has been absent for too long')).toBeInTheDocument()
  })

  it('renders without verification icon when not verified', () => {
    const presenceNotVerified = { ...mockPresence, is_verified: false }
    render(<ParticipantPresenceCard presence={presenceNotVerified} />)

    expect(screen.queryByTitle('Verified')).not.toBeInTheDocument()
  })
})
