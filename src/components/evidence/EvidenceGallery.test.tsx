/**
 * Evidence Gallery Tests — Milestone 15
 *
 * Verifies photo/video rendering, synchronization-state badges, loading /
 * empty / error states, keyboard-accessible thumbnails, and lightbox open.
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { userEvent } from '@testing-library/user-event'
import { EvidenceGallery } from './EvidenceGallery'
import type { Evidence } from '@/types/evidence'

const evidence: Evidence[] = [
  {
    id: 'e1',
    local_id: 'l1',
    assignment_id: 'a1',
    file_type: 'photo',
    file_name: 'photo.jpg',
    file_size: 2048,
    mime_type: 'image/jpeg',
    url: 'https://example.test/photo.jpg',
    upload_status: 'succeeded',
    created_at: '2026-08-01T10:00:00Z',
    synchronized_at: '2026-08-01T10:05:00Z',
  },
  {
    id: 'e2',
    local_id: 'l2',
    assignment_id: 'a1',
    file_type: 'video',
    file_name: 'clip.mp4',
    file_size: 4096,
    mime_type: 'video/mp4',
    url: 'https://example.test/clip.mp4',
    duration: 65,
    upload_status: 'succeeded',
    created_at: '2026-08-01T10:00:00Z',
    synchronized_at: '2026-08-01T10:05:00Z',
  },
  {
    local_id: 'l3',
    assignment_id: 'a1',
    file_type: 'photo',
    file_name: 'pending.jpg',
    file_size: 1024,
    mime_type: 'image/jpeg',
    upload_status: 'pending',
    created_at: '2026-08-01T10:00:00Z',
  },
  {
    local_id: 'l4',
    assignment_id: 'a1',
    file_type: 'photo',
    file_name: 'failed.jpg',
    file_size: 1024,
    mime_type: 'image/jpeg',
    upload_status: 'failed',
    error: 'Upload failed',
    created_at: '2026-08-01T10:00:00Z',
  },
]

describe('EvidenceGallery', () => {
  it('renders the loading skeleton', () => {
    const { container } = render(<EvidenceGallery isLoading />)
    expect(container.querySelectorAll('.animate-pulse').length).toBeGreaterThan(0)
  })

  it('renders the error state with a retry action', async () => {
    const user = userEvent.setup()
    const onRetry = vi.fn()
    render(<EvidenceGallery error={new Error('boom')} onRetry={onRetry} />)

    expect(screen.getByText('Failed to load evidence gallery')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /retry/i }))
    expect(onRetry).toHaveBeenCalledTimes(1)
  })

  it('renders the empty state', () => {
    render(<EvidenceGallery evidence={[]} />)
    expect(screen.getByText('No evidence yet')).toBeInTheDocument()
  })

  it('renders photos, videos and synchronization-state badges', () => {
    render(<EvidenceGallery evidence={evidence} />)

    expect(screen.getByText('photo.jpg')).toBeInTheDocument()
    expect(screen.getByText('clip.mp4')).toBeInTheDocument()
    expect(screen.getByText('pending.jpg')).toBeInTheDocument()
    expect(screen.getByText('failed.jpg')).toBeInTheDocument()

    // Status is conveyed by text + icon, not colour alone.
    expect(screen.getAllByText('Synced')).toHaveLength(2)
    expect(screen.getByText('Pending')).toBeInTheDocument()
    expect(screen.getByText('Failed')).toBeInTheDocument()

    // Video duration overlay (65s → 1:05).
    expect(screen.getByText('1:05')).toBeInTheDocument()
  })

  it('exposes synchronized thumbnails as keyboard-accessible buttons and opens the lightbox', async () => {
    const user = userEvent.setup()
    render(<EvidenceGallery evidence={evidence} />)

    const photoButton = screen.getByRole('button', { name: /view photo: photo\.jpg/i })
    expect(photoButton).toBeInTheDocument()

    // Only the thumbnail before opening; the lightbox adds a second image.
    expect(screen.getAllByAltText('photo.jpg')).toHaveLength(1)
    await user.click(photoButton)
    expect(screen.getAllByAltText('photo.jpg')).toHaveLength(2)
  })
})
