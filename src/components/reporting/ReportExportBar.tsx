import { useEffect, useState } from 'react'
import { AlertCircle, CheckCircle2, Download } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useReportExport } from '@/hooks/use-report-export'
import type { ReportFormat, ReportType } from '@/types/reporting'

const FORMAT_OPTIONS: { value: ReportFormat; label: string }[] = [
  { value: 'CSV', label: 'CSV' },
  { value: 'XLSX', label: 'Excel (XLSX)' },
]

export interface ReportExportBarProps {
  reportType: ReportType
  filenameStem: string
  /** Disable when the underlying report cannot be exported (e.g. no event chosen). */
  disabled?: boolean
  disabledReason?: string
  /** ISSUE #3 FIX: Optional event ID for attendance reports */
  eventId?: string
}

/**
 * Format picker + export button with progress, failure and success states.
 *
 * Exports are synchronous (the contract has no async export job), so "progress"
 * is simply the in-flight button state — there is nothing to poll. The success
 * confirmation auto-clears so it does not linger as stale UI after a second
 * export, and clears immediately if the format changes.
 */
export function ReportExportBar({
  reportType,
  filenameStem,
  disabled = false,
  disabledReason,
  eventId,
}: ReportExportBarProps) {
  const [format, setFormat] = useState<ReportFormat>('CSV')
  const { exportReport, isExporting, isSuccess, errorMessage, lastFormat, reset } = useReportExport(
    reportType,
    filenameStem,
    eventId,
  )

  // A confirmation from a previous export is stale once the user changes format.
  useEffect(() => {
    reset()
  }, [format, reportType, reset])

  // Auto-dismiss the success note so it does not imply the file is being
  // prepared again on a later visit.
  useEffect(() => {
    if (!isSuccess) return
    const timer = setTimeout(reset, 5000)
    return () => clearTimeout(timer)
  }, [isSuccess, reset])

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-end gap-2">
        <div className="w-40">
          <Select value={format} onValueChange={(value) => setFormat(value as ReportFormat)}>
            <SelectTrigger aria-label="Export format">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {FORMAT_OPTIONS.map((option) => (
                <SelectItem key={option.value} value={option.value}>
                  {option.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <Button
          onClick={() => exportReport(format)}
          disabled={disabled || isExporting}
          loading={isExporting}
          title={disabled ? disabledReason : undefined}
        >
          <Download className="mr-2 h-4 w-4" aria-hidden="true" />
          {isExporting ? 'Preparing…' : 'Export'}
        </Button>
      </div>

      {disabled && disabledReason && (
        <p className="text-xs text-muted-foreground">{disabledReason}</p>
      )}

      {errorMessage && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription>{errorMessage}</AlertDescription>
        </Alert>
      )}

      {isSuccess && lastFormat && (
        <Alert>
          <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
          <AlertDescription>
            Exported as {lastFormat}. Check your downloads folder.
          </AlertDescription>
        </Alert>
      )}
    </div>
  )
}
