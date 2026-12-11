import { useMutation } from '@tanstack/react-query'
import { reportingService } from '@/services/reporting-service'
import { buildExportFilename, downloadBlob } from '@/lib/download'
import { isApiError } from '@/lib/api'
import type { ReportFormat, ReportType } from '@/types/reporting'

/**
 * Export a report to a downloaded file.
 *
 * Wraps `GET /reports/export` and the browser download in one place so every
 * report screen exports the same way. Previously the object-URL dance was
 * inlined in ExportDialog and hardcoded to the ATTENDANCE report — it revoked
 * the URL synchronously (which can cancel the download before the browser reads
 * it) and could not export the other three report types at all.
 *
 * Exports are synchronous per the contract: the request resolves with the file
 * Blob, so `isPending` is the whole "in progress" story — there is no job to
 * poll. Read `isSuccess` for the confirmation and `error` for the failure.
 */
export interface UseReportExportResult {
  /** Kick off an export for the given format. */
  exportReport: (format: ReportFormat) => void
  isExporting: boolean
  isSuccess: boolean
  /** Normalised message when the export failed, else null. */
  errorMessage: string | null
  /** The format of the most recent successful export, for the confirmation. */
  lastFormat: ReportFormat | null
  reset: () => void
}

export function useReportExport(
  reportType: ReportType,
  /** Human filename stem, e.g. the event name or "all-events". */
  filenameStem: string,
  /** ISSUE #3 FIX: Optional event ID for attendance reports */
  eventId?: string,
): UseReportExportResult {
  const mutation = useMutation<Blob, unknown, ReportFormat>({
    mutationFn: (format) => reportingService.export(reportType, format, eventId),
    onSuccess: (blob, format) => {
      const extension = format.toLowerCase() as 'csv' | 'xlsx'
      downloadBlob(blob, buildExportFilename(`${filenameStem}-${reportType.toLowerCase()}`, extension))
    },
  })

  const errorMessage = mutation.isError
    ? isApiError(mutation.error)
      ? mutation.error.message
      : 'Export failed. Please try again.'
    : null

  return {
    exportReport: (format) => mutation.mutate(format),
    isExporting: mutation.isPending,
    isSuccess: mutation.isSuccess,
    errorMessage,
    lastFormat: mutation.isSuccess ? mutation.variables ?? null : null,
    reset: mutation.reset,
  }
}
