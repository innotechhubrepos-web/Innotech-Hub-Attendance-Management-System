/**
 * Evidence Display Component — Phase 3: Reusable Components
 * Milestone 14 — Display evidence files with previews
 */

import { FileText, FileIcon, Download, Image as ImageIcon } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'

interface Evidence {
  id: string
  filename: string
  file_type: string
  file_size?: number
  upload_date?: string
  url?: string
}

interface EvidenceDisplayProps {
  evidence?: Evidence[]
  isLoading?: boolean
  inline?: boolean
}

function formatFileSize(bytes?: number): string {
  if (!bytes) return ''
  const units = ['B', 'KB', 'MB', 'GB']
  let size = bytes
  let unitIndex = 0

  while (size >= 1024 && unitIndex < units.length - 1) {
    size /= 1024
    unitIndex++
  }

  return `${size.toFixed(1)} ${units[unitIndex]}`
}

function getFileIcon(fileType: string) {
  if (fileType.startsWith('image/')) {
    return <ImageIcon className="h-5 w-5 text-blue-500" />
  }
  if (fileType.includes('pdf')) {
    return <FileText className="h-5 w-5 text-red-500" />
  }
  return <FileIcon className="h-5 w-5 text-gray-500" />
}

function isSupportedImageType(fileType: string): boolean {
  return ['image/jpeg', 'image/png', 'image/gif', 'image/webp'].includes(fileType)
}

export function EvidenceDisplay({
  evidence = [],
  isLoading = false,
  inline = false,
}: EvidenceDisplayProps) {
  if (isLoading) {
    return (
      <div className="space-y-2">
        {[...Array(2)].map((_, i) => (
          <div key={i} className="animate-pulse h-16 bg-gray-100 rounded" />
        ))}
      </div>
    )
  }

  if (!evidence || evidence.length === 0) {
    return (
      <div className={inline ? 'text-xs text-gray-500' : 'text-center py-6'}>
        <p className={inline ? '' : 'text-gray-600'}>
          No evidence files
        </p>
      </div>
    )
  }

  const containerClass = inline
    ? 'flex flex-col gap-2'
    : 'grid grid-cols-1 md:grid-cols-2 gap-4'

  return (
    <div className={containerClass}>
      {evidence.map((file) => (
        <div key={file.id} className={inline ? 'flex items-start gap-2' : ''}>
          {isSupportedImageType(file.file_type) && file.url ? (
            // Image preview card
            <Card className={inline ? 'w-full' : ''}>
              <CardContent className="p-2">
                <div className="flex flex-col gap-2">
                  <img
                    src={file.url}
                    alt={file.filename}
                    className={inline ? 'h-24 w-full object-cover rounded' : 'h-40 w-full object-cover rounded'}
                  />
                  <div className={inline ? 'text-xs space-y-0.5' : 'text-sm space-y-1'}>
                    <p className="font-medium truncate text-gray-900">
                      {file.filename}
                    </p>
                    <div className="text-gray-600 flex items-center justify-between">
                      <span>{formatFileSize(file.file_size)}</span>
                      {file.url && (
                        <Button
                          asChild
                          variant="ghost"
                          size="sm"
                          className="h-auto p-0 text-blue-600 hover:text-blue-700"
                        >
                          <a href={file.url} download target="_blank" rel="noopener noreferrer">
                            <Download className="h-4 w-4" />
                          </a>
                        </Button>
                      )}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          ) : (
            // Document/file card
            <Card className={inline ? 'w-full' : ''}>
              <CardContent className="p-3">
                <div className={inline ? 'flex items-start gap-2' : 'flex items-start gap-3'}>
                  <div className="flex-shrink-0">
                    {getFileIcon(file.file_type)}
                  </div>
                  <div className={inline ? 'flex-1 min-w-0' : 'flex-1'}>
                    <p className={`font-medium truncate text-gray-900 ${inline ? 'text-xs' : 'text-sm'}`}>
                      {file.filename}
                    </p>
                    <div className={`text-gray-600 flex items-center gap-2 ${inline ? 'text-xs' : 'text-sm'}`}>
                      <span>{formatFileSize(file.file_size)}</span>
                      {file.upload_date && (
                        <>
                          <span>•</span>
                          <span>{new Date(file.upload_date).toLocaleDateString()}</span>
                        </>
                      )}
                    </div>
                  </div>
                  {file.url && (
                    <Button
                      asChild
                      variant="ghost"
                      size="sm"
                      className="h-auto p-0.5 text-blue-600 hover:text-blue-700 flex-shrink-0"
                    >
                      <a href={file.url} download target="_blank" rel="noopener noreferrer">
                        <Download className={inline ? 'h-3 w-3' : 'h-4 w-4'} />
                      </a>
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      ))}
    </div>
  )
}
