/**
 * Evidence Preview Component — Milestone 15
 *
 * Displays a preview of a selected photo or video before upload.
 * Shows thumbnail, file information, and remove button.
 */

import { useEffect, useState } from 'react'
import { X, Loader2, AlertCircle } from 'lucide-react'
import type { FileToUpload } from '@/types/evidence'
import { Card } from '@/components/ui/card'

interface EvidencePreviewProps {
  evidence: FileToUpload
  onRemove: () => void
  isRemoving?: boolean
}

export function EvidencePreview({ evidence, onRemove, isRemoving = false }: EvidencePreviewProps) {
  const [preview, setPreview] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  // Generate preview URL
  useEffect(() => {
    if (evidence.preview_url) {
      setPreview(evidence.preview_url)
      return
    }

    // Create preview from file
    const reader = new FileReader()
    reader.onload = (e) => {
      setPreview(e.target?.result as string)
    }
    reader.onerror = () => {
      setError('Failed to load preview')
    }

    reader.readAsDataURL(evidence.file)
  }, [evidence])

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
  }

  const formatDuration = (seconds?: number) => {
    if (!seconds) return null
    const mins = Math.floor(seconds / 60)
    const secs = Math.floor(seconds % 60)
    return `${mins}:${secs.toString().padStart(2, '0')}`
  }

  const isVideo = evidence.file.type.startsWith('video/')
  const isPhoto = evidence.file.type.startsWith('image/')

  return (
    <Card className="relative overflow-hidden bg-white border border-gray-200">
      {/* Preview image/video thumbnail */}
      <div className="relative bg-gray-100 aspect-square overflow-hidden">
        {error ? (
          <div className="flex items-center justify-center w-full h-full bg-gray-50">
            <div className="text-center">
              <AlertCircle className="w-8 h-8 mx-auto text-red-500 mb-2" />
              <p className="text-sm text-gray-600">{error}</p>
            </div>
          </div>
        ) : preview ? (
          <>
            {isPhoto && (
              <img src={preview} alt="preview" className="w-full h-full object-cover" />
            )}
            {isVideo && (
              <video src={preview} className="w-full h-full object-cover" />
            )}
            {/* Duration overlay for videos */}
            {isVideo && evidence.duration && (
              <div className="absolute bottom-2 right-2 bg-black/75 text-white text-xs px-2 py-1 rounded">
                {formatDuration(evidence.duration)}
              </div>
            )}
          </>
        ) : (
          <div className="flex items-center justify-center w-full h-full">
            <Loader2 className="w-6 h-6 text-gray-400 animate-spin" />
          </div>
        )}
      </div>

      {/* File information */}
      <div className="p-3">
        <p className="text-sm font-medium text-gray-900 truncate">{evidence.file.name}</p>
        <p className="text-xs text-gray-500 mt-1">{formatFileSize(evidence.file.size)}</p>

        {/* Upload progress (if uploading) */}
        {evidence.upload_status === 'uploading' && evidence.progress !== undefined && (
          <div className="mt-2">
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs text-gray-600">Uploading</span>
              <span className="text-xs text-gray-600">{evidence.progress}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-1">
              <div
                className="bg-blue-600 h-1 rounded-full transition-all"
                style={{ width: `${evidence.progress}%` }}
              />
            </div>
          </div>
        )}

        {/* Status badge */}
        <div className="mt-2">
          {evidence.upload_status === 'pending' && (
            <span className="inline-block px-2 py-1 text-xs bg-yellow-100 text-yellow-800 rounded">
              Pending
            </span>
          )}
          {evidence.upload_status === 'uploading' && (
            <span className="inline-block px-2 py-1 text-xs bg-blue-100 text-blue-800 rounded">
              Uploading...
            </span>
          )}
          {evidence.upload_status === 'succeeded' && (
            <span className="inline-block px-2 py-1 text-xs bg-green-100 text-green-800 rounded">
              Uploaded
            </span>
          )}
          {evidence.upload_status === 'failed' && (
            <span className="inline-block px-2 py-1 text-xs bg-red-100 text-red-800 rounded">
              Failed
            </span>
          )}
        </div>

        {/* Error message */}
        {evidence.error && (
          <p className="text-xs text-red-600 mt-2">{evidence.error}</p>
        )}
      </div>

      {/* Remove button (only before upload succeeds) */}
      {evidence.upload_status !== 'uploading' && evidence.upload_status !== 'succeeded' && (
        <button
          onClick={onRemove}
          disabled={isRemoving}
          className="absolute top-2 right-2 p-1.5 bg-red-500 text-white rounded-full hover:bg-red-600 disabled:opacity-50 transition-colors"
          title="Remove"
        >
          {isRemoving ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <X className="w-4 h-4" />
          )}
        </button>
      )}
    </Card>
  )
}
