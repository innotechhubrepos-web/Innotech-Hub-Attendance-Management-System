/**
 * Evidence Upload Hook Tests — Module 11 (assignment-scoped endpoints)
 *
 * Covers both branches of the upload mutation:
 *  - online  → delegates to evidenceService.uploadPhotos / uploadVideos
 *  - offline → persists the real Blob to IndexedDB via storePendingEvidenceWithBlob
 */

import { type ReactNode } from 'react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useEvidenceUpload } from './use-evidence-upload'
import { evidenceService } from '@/services/evidence-service'
import { storePendingEvidenceWithBlob } from '@/lib/db/offline-db'

vi.mock('@/services/evidence-service', () => ({
  evidenceService: {
    uploadPhotos: vi.fn(),
    uploadVideos: vi.fn(),
  },
}))

vi.mock('@/lib/db/offline-db', () => ({
  storePendingEvidenceWithBlob: vi.fn().mockResolvedValue(undefined),
}))

const mockIsOffline = vi.fn(() => false)
vi.mock('@/lib/connectivity', () => ({
  useOfflineState: () => mockIsOffline(),
}))

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  })

  return function Wrapper({ children }: { children: ReactNode }) {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  }
}

describe('useEvidenceUpload', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockIsOffline.mockReturnValue(false)
    vi.mocked(evidenceService.uploadPhotos).mockResolvedValue(0)
    vi.mocked(evidenceService.uploadVideos).mockResolvedValue(0)
  })

  it('splits files and calls uploadPhotos and uploadVideos when online', async () => {
    vi.mocked(evidenceService.uploadPhotos).mockResolvedValue(1)
    vi.mocked(evidenceService.uploadVideos).mockResolvedValue(1)

    const { result } = renderHook(() => useEvidenceUpload('assign1'), {
      wrapper: createWrapper(),
    })

    const photo = new File(['bytes'], 'photo.jpg', { type: 'image/jpeg' })
    const video = new File(['bytes'], 'clip.mp4', { type: 'video/mp4' })

    result.current.mutate({ files: [photo, video] })

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true)
    })

    expect(evidenceService.uploadPhotos).toHaveBeenCalledWith('assign1', [photo])
    expect(evidenceService.uploadVideos).toHaveBeenCalledWith('assign1', [video])
    expect(storePendingEvidenceWithBlob).not.toHaveBeenCalled()
  })

  it('stores the actual file bytes in IndexedDB with assignment_id when offline', async () => {
    mockIsOffline.mockReturnValue(true)

    const { result } = renderHook(() => useEvidenceUpload('assign1'), {
      wrapper: createWrapper(),
    })

    const file = new File(['real-bytes'], 'photo.jpg', { type: 'image/jpeg' })

    result.current.mutate({ files: [file] })

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true)
    })

    expect(evidenceService.uploadPhotos).not.toHaveBeenCalled()
    expect(evidenceService.uploadVideos).not.toHaveBeenCalled()

    expect(storePendingEvidenceWithBlob).toHaveBeenCalledTimes(1)
    const [records] = vi.mocked(storePendingEvidenceWithBlob).mock.calls[0]
    expect(records).toHaveLength(1)
    expect(records[0].file).toBe(file)
    expect(records[0].file_name).toBe('photo.jpg')
    expect(records[0].mime_type).toBe('image/jpeg')
    expect(records[0].assignment_id).toBe('assign1')
    expect(records[0].upload_status).toBe('pending')
  })

  it('handles upload errors', async () => {
    const error = new Error('Upload failed')
    vi.mocked(evidenceService.uploadPhotos).mockRejectedValue(error)

    const { result } = renderHook(() => useEvidenceUpload('assign1'), {
      wrapper: createWrapper(),
    })

    const file = new File(['content'], 'photo.jpg', { type: 'image/jpeg' })
    result.current.mutate({ files: [file] })

    await waitFor(() => {
      expect(result.current.isError).toBe(true)
    })

    expect(result.current.error).toEqual(error)
  })

  it('tracks pending state during upload', async () => {
    vi.mocked(evidenceService.uploadPhotos).mockImplementation(
      () => new Promise((resolve) => setTimeout(() => resolve(1), 50)),
    )

    const { result } = renderHook(() => useEvidenceUpload('assign1'), {
      wrapper: createWrapper(),
    })

    const file = new File(['content'], 'photo.jpg', { type: 'image/jpeg' })
    expect(result.current.isPending).toBe(false)

    result.current.mutate({ files: [file] })

    await waitFor(() => {
      expect(result.current.isPending).toBe(true)
    })

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true)
    })
  })
})
