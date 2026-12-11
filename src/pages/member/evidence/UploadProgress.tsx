/**
 * Upload Progress Component — Milestone 15 Phase 3
 *
 * Displays upload progress for evidence files with:
 * - Overall progress bar (0-100%)
 * - Per-file progress display
 * - Per-file status indicators
 * - Retry buttons for failed uploads
 * - Animated progress updates
 */

import { AlertCircle, CheckCircle, Loader2, RotateCcw, XCircle } from 'lucide-react'
import type { FileProgress, UploadStatus } from '@/types/evidence'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'

interface UploadProgressProps {
  files: FileProgress[]
  overall: number // 0-100
  isUploading: boolean
  onRetry?: (fileId: string) => void
}

export function UploadProgress({
  files,
  overall,
  isUploading,
  onRetry,
}: UploadProgressProps) {
  const getStatusIcon = (status: UploadStatus) => {
    switch (status) {
      case 'pending':
        return <AlertCircle className="w-4 h-4 text-gray-400" />
      case 'uploading':
        return <Loader2 className="w-4 h-4 text-blue-600 animate-spin" />
      case 'succeeded':
        return <CheckCircle className="w-4 h-4 text-green-600" />
      case 'failed':
        return <XCircle className="w-4 h-4 text-red-600" />
      default:
        return null
    }
  }

  const getStatusLabel = (status: UploadStatus) => {
    switch (status) {
      case 'pending':
        return 'Pending'
      case 'uploading':
        return 'Uploading'
      case 'succeeded':
        return 'Uploaded'
      case 'failed':
        return 'Failed'
      default:
        return 'Unknown'
    }
  }

  const getStatusColor = (status: UploadStatus) => {
    switch (status) {
      case 'pending':
        return 'bg-gray-50'
      case 'uploading':
        return 'bg-blue-50'
      case 'succeeded':
        return 'bg-green-50'
      case 'failed':
        return 'bg-red-50'
      default:
        return 'bg-white'
    }
  }

  const totalFiles = files.length
  const uploadedFiles = files.filter((f) => f.status === 'succeeded').length
  const failedFiles = files.filter((f) => f.status === 'failed').length

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base flex items-center gap-2">
          {isUploading && <Loader2 className="w-5 h-5 text-blue-600 animate-spin" />}
          Upload Progress
        </CardTitle>
        <p className="text-sm text-gray-600 mt-2">
          {uploadedFiles} of {totalFiles} files uploaded
          {failedFiles > 0 && <span className="text-red-600 ml-2">• {failedFiles} failed</span>}
        </p>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Overall progress */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium text-gray-700">Overall Progress</span>
            <span className="text-sm font-medium text-gray-700">{Math.round(overall)}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
            <div
              className="bg-gradient-to-r from-blue-500 to-blue-600 h-3 rounded-full transition-all duration-300 ease-out"
              style={{ width: `${overall}%` }}
            />
          </div>
        </div>

        {/* Per-file list */}
        <div className="space-y-3">
          {files.map((file) => (
            <div key={file.file_id} className={`p-3 rounded-lg border ${getStatusColor(file.status)}`}>
              {/* File header */}
              <div className="flex items-start gap-3">
                <div className="mt-0.5">{getStatusIcon(file.status)}</div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 truncate">
                    {file.file_name}
                  </p>
                  <div className="flex items-center gap-2 mt-1">
                    <span className="text-xs text-gray-600">
                      {getStatusLabel(file.status)}
                    </span>
                    {file.status === 'uploading' && (
                      <span className="text-xs text-gray-600">
                        • {file.progress}%
                      </span>
                    )}
                  </div>
                </div>

                {/* Retry button */}
                {file.status === 'failed' && onRetry && (
                  <Button
                    onClick={() => onRetry(file.file_id)}
                    size="sm"
                    variant="outline"
                    className="flex-shrink-0"
                  >
                    <RotateCcw className="w-3 h-3 mr-1" />
                    Retry
                  </Button>
                )}
              </div>

              {/* Progress bar for uploading files */}
              {file.status === 'uploading' && (
                <div className="mt-2 ml-7">
                  <div className="w-full bg-gray-200 rounded-full h-2 overflow-hidden">
                    <div
                      className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                      style={{ width: `${file.progress}%` }}
                    />
                  </div>
                </div>
              )}

              {/* Error message */}
              {file.error && (
                <p className="text-xs text-red-600 mt-2 ml-7">{file.error}</p>
              )}
            </div>
          ))}
        </div>

        {/* Upload complete message */}
        {!isUploading && failedFiles === 0 && uploadedFiles === totalFiles && (
          <Alert className="border-green-200 bg-green-50">
            <CheckCircle className="h-4 w-4 text-green-600" />
            <AlertDescription className="text-green-800">
              All files uploaded successfully!
            </AlertDescription>
          </Alert>
        )}

        {/* Partial failure message */}
        {!isUploading && failedFiles > 0 && (
          <Alert className="border-yellow-200 bg-yellow-50">
            <AlertCircle className="h-4 w-4 text-yellow-600" />
            <AlertDescription className="text-yellow-800">
              {uploadedFiles} file(s) uploaded. {failedFiles} file(s) failed. Please retry failed uploads.
            </AlertDescription>
          </Alert>
        )}
      </CardContent>
    </Card>
  )
}
