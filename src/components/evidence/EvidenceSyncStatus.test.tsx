/**
 * Evidence Sync Status Tests — Milestone 15
 *
 * Verifies the offline/synchronization integration: pending display, offline
 * badge, manual sync, auto-sync on reconnect, and lost-evidence messaging.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, act } from '@testing-library/react'
import { userEvent } from '@testing-library/user-event'
import { EvidenceSyncStatus } from './EvidenceSyncStatus'

const mockUseOfflineState = vi.fn()
let connectivityCallback: ((online: boolean) => void) | null = null
vi.mock('@/lib/connectivity', () => ({
  useOfflineState: () => mockUseOfflineState(),
  useOnConnectivityChange: (cb: (online: boolean) => void) => {
    connectivityCallback = cb
  },
}))

const mockUsePendingEvidenceQuery = vi.fn()
vi.mock('@/hooks/use-offline-state', () => ({
  usePendingEvidenceQuery: () => mockUsePendingEvidenceQuery(),
}))

const mockSync = vi.fn()
const mockUseSynchronization = vi.fn()
vi.mock('@/hooks/use-synchronization', () => ({
  useSynchronization: () => mockUseSynchronization(),
}))

describe('EvidenceSyncStatus', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    connectivityCallback = null
    mockUseOfflineState.mockReturnValue(false)
    mockUsePendingEvidenceQuery.mockReturnValue({ data: [] })
    mockUseSynchronization.mockReturnValue({
      mutate: mockSync,
      isPending: false,
      data: undefined,
    })
  })

  it('renders nothing when online with no pending, syncing, or lost items', () => {
    const { container } = render(<EvidenceSyncStatus assignmentId="act1" />)
    expect(container).toBeEmptyDOMElement()
  })

  it('renders nothing when there is no activity id', () => {
    mockUseOfflineState.mockReturnValue(true)
    const { container } = render(<EvidenceSyncStatus assignmentId={undefined} />)
    expect(container).toBeEmptyDOMElement()
  })

  it('shows the offline state', () => {
    mockUseOfflineState.mockReturnValue(true)
    render(<EvidenceSyncStatus assignmentId="act1" />)
    expect(screen.getByText('You are offline')).toBeInTheDocument()
  })

  it('shows a manual "Sync now" action when online with pending evidence', async () => {
    const user = userEvent.setup()
    mockUsePendingEvidenceQuery.mockReturnValue({ data: [{ local_id: 'a' }, { local_id: 'b' }] })
    render(<EvidenceSyncStatus assignmentId="act1" />)

    const button = screen.getByRole('button', { name: /sync now/i })
    await user.click(button)
    expect(mockSync).toHaveBeenCalledTimes(1)
  })

  it('shows the syncing state', () => {
    mockUsePendingEvidenceQuery.mockReturnValue({ data: [{ local_id: 'a' }] })
    mockUseSynchronization.mockReturnValue({ mutate: mockSync, isPending: true, data: undefined })
    render(<EvidenceSyncStatus assignmentId="act1" />)
    expect(screen.getByText(/Syncing/i)).toBeInTheDocument()
  })

  it('automatically syncs when connectivity is restored', () => {
    mockUsePendingEvidenceQuery.mockReturnValue({ data: [{ local_id: 'a' }] })
    render(<EvidenceSyncStatus assignmentId="act1" />)

    expect(mockSync).not.toHaveBeenCalled()
    act(() => connectivityCallback?.(true))
    expect(mockSync).toHaveBeenCalledTimes(1)
  })

  it('surfaces lost evidence and offers recapture', async () => {
    const user = userEvent.setup()
    const onRecapture = vi.fn()
    mockUseSynchronization.mockReturnValue({
      mutate: mockSync,
      isPending: false,
      data: { lost_evidence_count: 2, errors: [], synced_ids: [], failed_ids: [] },
    })
    render(<EvidenceSyncStatus assignmentId="act1" onRecapture={onRecapture} />)

    expect(screen.getByText(/must be captured again/i)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /capture again/i }))
    expect(onRecapture).toHaveBeenCalledTimes(1)
  })
})
