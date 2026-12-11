/**
 * Upload Progress Tests — Milestone 15
 *
 * Verifies overall + per-file progress, status labels, retry for failed
 * uploads, and the success / partial-failure summaries.
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { userEvent } from '@testing-library/user-event'
import { UploadProgress } from './UploadProgress'
import type { FileProgress } from '@/types/evidence'

const files: FileProgress[] = [
  { file_id: 'f1', file_name: 'photo1.jpg', progress: 100, status: 'succeeded' },
  { file_id: 'f2', file_name: 'photo2.jpg', progress: 40, status: 'uploading' },
  { file_id: 'f3', file_name: 'video.mp4', progress: 0, status: 'failed', error: 'Network error' },
]

describe('UploadProgress', () => {
  it('shows the overall progress percentage', () => {
    render(<UploadProgress files={files} overall={47} isUploading />)
    expect(screen.getByText('47%')).toBeInTheDocument()
    expect(screen.getByText('Overall Progress')).toBeInTheDocument()
  })

  it('summarizes uploaded and failed counts', () => {
    render(<UploadProgress files={files} overall={47} isUploading />)
    expect(screen.getByText(/1 of 3 files uploaded/i)).toBeInTheDocument()
    expect(screen.getByText(/1 failed/i)).toBeInTheDocument()
  })

  it('renders per-file names and status labels', () => {
    render(<UploadProgress files={files} overall={47} isUploading />)
    expect(screen.getByText('photo1.jpg')).toBeInTheDocument()
    expect(screen.getByText('video.mp4')).toBeInTheDocument()
    expect(screen.getByText('Uploaded')).toBeInTheDocument()
    expect(screen.getByText('Uploading')).toBeInTheDocument()
    expect(screen.getByText('Failed')).toBeInTheDocument()
    expect(screen.getByText('Network error')).toBeInTheDocument()
  })

  it('offers retry for failed files and invokes the callback', async () => {
    const user = userEvent.setup()
    const onRetry = vi.fn()
    render(<UploadProgress files={files} overall={47} isUploading={false} onRetry={onRetry} />)

    const retry = screen.getByRole('button', { name: /retry/i })
    await user.click(retry)
    expect(onRetry).toHaveBeenCalledWith('f3')
  })

  it('shows a success message when all files uploaded', () => {
    const done: FileProgress[] = [
      { file_id: 'f1', file_name: 'a.jpg', progress: 100, status: 'succeeded' },
      { file_id: 'f2', file_name: 'b.jpg', progress: 100, status: 'succeeded' },
    ]
    render(<UploadProgress files={done} overall={100} isUploading={false} />)
    expect(screen.getByText(/All files uploaded successfully/i)).toBeInTheDocument()
  })

  it('shows a partial-failure message when some files fail', () => {
    render(<UploadProgress files={files} overall={47} isUploading={false} />)
    expect(screen.getByText(/Please retry failed uploads/i)).toBeInTheDocument()
  })
})
