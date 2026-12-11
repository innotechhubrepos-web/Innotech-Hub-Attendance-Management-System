/**
 * Report List Item Component
 * 
 * Displays a single report in the reports list with status and actions.
 */

import { Download, Trash2, AlertCircle, Loader2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Alert, AlertDescription } from '@/components/ui/alert'
import type { Report, ReportFormat } from '@/types/activity'

interface ReportListItemProps {
  report: Report | {
    id: string
    type: string
    generated_date: string
    generated_by_user_id: string
    generated_by_name?: string
    status: string
    error_message?: string
    formats_available: string[]
    metadata?: Record<string, unknown>
  }
  onDownload?: (reportId: string, format: ReportFormat) => void
  onDelete?: (reportId: string) => void
  isDownloading?: boolean
  isDeleting?: boolean
}

const STATUS_COLORS: Record<string, string> = {
  generating: 'bg-blue-100 text-blue-800',
  ready: 'bg-green-100 text-green-800',
  failed: 'bg-red-100 text-red-800',
}

const REPORT_TYPE_LABELS: Record<string, string> = {
  completion: 'Completion Report',
  performance: 'Performance Report',
  member_summary: 'Member Summary',
  trend: 'Trend Report',
}

/**
 * Report List Item
 */
export function ReportListItem({
  report,
  onDownload,
  onDelete,
  isDownloading = false,
  isDeleting = false,
}: ReportListItemProps) {
  const generatedDate = new Date(report.generated_date)
  const isReady = report.status === 'ready'
  const isFailed = report.status === 'failed'

  return (
    <div className="flex items-center justify-between p-4 border rounded-lg hover:bg-muted/50 transition-colors">
      {/* Report Info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-3 mb-2">
          <h4 className="font-medium">
            {REPORT_TYPE_LABELS[report.type] || report.type}
          </h4>
          <Badge className={STATUS_COLORS[report.status]}>
            {report.status === 'generating' && (
              <>
                <Loader2 className="mr-1 h-3 w-3 animate-spin" />
                Generating
              </>
            )}
            {report.status === 'ready' && 'Ready'}
            {report.status === 'failed' && 'Failed'}
          </Badge>
        </div>

        {/* Error Message */}
        {isFailed && report.error_message && (
          <Alert variant="destructive" className="mt-2">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription className="text-xs">
              {report.error_message}
            </AlertDescription>
          </Alert>
        )}

        {/* Metadata */}
        <p className="text-sm text-muted-foreground">
          Generated {generatedDate.toLocaleDateString()} at{' '}
          {generatedDate.toLocaleTimeString()} by {report.generated_by_name || 'Admin'}
        </p>

        {/* Report Metadata */}
        {report.metadata && typeof report.metadata === 'object' && (() => {
          const meta = report.metadata as Record<string, unknown>
          const items: React.ReactNode[] = []
          
          if (meta.activity_count) {
            items.push(
              <p key="activity">Activities: {String(meta.activity_count)}</p>
            )
          }
          
          if (meta.completion_rate) {
            items.push(
              <p key="rate">
                Completion Rate:{' '}
                {typeof meta.completion_rate === 'number'
                  ? (meta.completion_rate * 100).toFixed(1)
                  : String(meta.completion_rate)}
                %
              </p>
            )
          }
          
          return items.length > 0 ? (
            <div className="text-xs text-muted-foreground mt-1 space-y-1">
              {items}
            </div>
          ) : null
        })()}
      </div>

      {/* Actions */}
      <div className="flex items-center gap-2">
        {isReady && report.formats_available.length > 0 ? (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                variant="outline"
                size="sm"
                disabled={isDownloading}
              >
                <Download className="mr-2 h-4 w-4" />
                Download
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              {report.formats_available.map((format) => (
                <DropdownMenuItem
                  key={format}
                  onClick={() =>
                    onDownload?.(report.id, format as ReportFormat)
                  }
                  disabled={isDownloading}
                >
                  {format.toUpperCase()}
                </DropdownMenuItem>
              ))}
            </DropdownMenuContent>
          </DropdownMenu>
        ) : (
          <Button
            variant="outline"
            size="sm"
            disabled
            title="Report is not ready to download"
          >
            <Download className="mr-2 h-4 w-4" />
            Download
          </Button>
        )}

        <Button
          variant="outline"
          size="sm"
          onClick={() => onDelete?.(report.id)}
          disabled={isDeleting}
          className="text-destructive hover:bg-destructive/10"
        >
          {isDeleting ? (
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
          ) : (
            <Trash2 className="mr-2 h-4 w-4" />
          )}
          Delete
        </Button>
      </div>
    </div>
  )
}
