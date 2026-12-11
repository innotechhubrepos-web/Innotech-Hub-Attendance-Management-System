/**
 * Evidence Upload Hook — API Contract compliant
 *
 * useEvidenceUpload(assignmentId) — uploads photos to /assignments/{id}/photos
 *   and videos to /assignments/{id}/videos. Stores to IndexedDB when offline.
 * useEvidenceGalleryQuery(assignmentId) — fetches from /assignments/{id}/evidence.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { evidenceService } from '@/services/evidence-service'
import { normalizeApiError } from '@/lib/api'
import { logger } from '@/lib/logger'
import { storePendingEvidenceWithBlob } from '@/lib/db/offline-db'
import { useOfflineState } from '@/lib/connectivity'
import type { PendingEvidenceRecord } from '@/types/evidence'

/**
 * Evidence upload mutation hook.
 * Splits files into photos and videos and calls separate contract endpoints.
 * Falls back to IndexedDB storage when offline.
 *
 * Usage:
 *   const { mutate, isPending } = useEvidenceUpload(assignmentId)
 *   mutate({ files })
 */
export function useEvidenceUpload(assignmentId: string) {
  const queryClient = useQueryClient()
  const isOffline = useOfflineState()

  return useMutation({
    mutationFn: async ({ files }: { files: File[] }) => {
      if (isOffline) {
        const pendingRecords: PendingEvidenceRecord[] = files.map((file) => ({
          local_id: `evidence-${Date.now()}-${Math.random().toString(36).slice(2)}`,
          assignment_id: assignmentId,
          file,
          file_name: file.name,
          file_type: file.type.startsWith('image/') ? 'photo' : 'video',
          mime_type: file.type,
          file_size: file.size,
          upload_status: 'pending' as const,
          created_at: new Date().toISOString(),
          progress: 0,
        }))

        await storePendingEvidenceWithBlob(pendingRecords)

        return pendingRecords.map((rec) => ({
          id: undefined,
          local_id: rec.local_id,
          assignment_id: rec.assignment_id,
          file_type: rec.file_type,
          file_name: rec.file_name,
          file_size: rec.file_size,
          mime_type: rec.mime_type,
          upload_status: rec.upload_status,
          created_at: rec.created_at,
        }))
      }

      // Online: upload photos and videos via separate contract endpoints
      const photos = files.filter((f) => f.type.startsWith('image/'))
      const videos = files.filter((f) => f.type.startsWith('video/'))

      await Promise.all([
        evidenceService.uploadPhotos(assignmentId, photos),
        evidenceService.uploadVideos(assignmentId, videos),
      ])

      return []
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['evidence-gallery', assignmentId] })
      queryClient.setQueryData(['pending-evidence', assignmentId], [])
    },
    onError: (error: unknown) => {
      const normalized = normalizeApiError(error)
      logger.error('Evidence upload failed:', normalized.message)
    },
  })
}

/**
 * Evidence gallery query hook.
 * Fetches all evidence for an assignment from GET /assignments/{assignmentId}/evidence.
 *
 * Usage:
 *   const { data: evidence, isLoading, error } = useEvidenceGalleryQuery(assignmentId)
 */
export function useEvidenceGalleryQuery(
  assignmentId: string | undefined,
  options?: { enabled?: boolean },
) {
  return useQuery({
    queryKey: ['evidence-gallery', assignmentId],
    queryFn: async () => {
      if (!assignmentId) return []
      return evidenceService.getEvidence(assignmentId)
    },
    enabled: !!assignmentId && (options?.enabled !== false),
    staleTime: 30000,
    gcTime: 300000,
  })
}
