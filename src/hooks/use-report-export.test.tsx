import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { renderHook, act, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useReportExport } from './use-report-export'
import { reportingService } from '@/services/reporting-service'
import * as download from '@/lib/download'

vi.mock('@/services/reporting-service', () => ({
  reportingService: { export: vi.fn() },
}))

function wrapper() {
  const client = new QueryClient({ defaultOptions: { mutations: { retry: false } } })
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  )
}

describe('useReportExport', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.spyOn(download, 'downloadBlob').mockImplementation(() => {})
  })
  afterEach(() => vi.restoreAllMocks())

  it('requests the given report type and downloads the returned blob', async () => {
    const blob = new Blob(['data'], { type: 'text/csv' })
    vi.mocked(reportingService.export).mockResolvedValue(blob)

    const { result } = renderHook(() => useReportExport('VOLUNTEERS', 'volunteers'), {
      wrapper: wrapper(),
    })

    act(() => result.current.exportReport('CSV'))

    await waitFor(() => expect(result.current.isSuccess).toBe(true))
    expect(reportingService.export).toHaveBeenCalledWith('VOLUNTEERS', 'CSV', undefined)
    expect(download.downloadBlob).toHaveBeenCalledTimes(1)

    // Filename carries the stem, the report type and a .csv extension.
    const [, filename] = vi.mocked(download.downloadBlob).mock.calls[0]
    expect(filename).toMatch(/^volunteers-volunteers-\d{4}-\d{2}-\d{2}\.csv$/)
    expect(result.current.lastFormat).toBe('CSV')
  })

  it('uses the xlsx extension for an Excel export', async () => {
    vi.mocked(reportingService.export).mockResolvedValue(new Blob(['x']))

    const { result } = renderHook(() => useReportExport('EVENTS', 'all-events'), {
      wrapper: wrapper(),
    })

    act(() => result.current.exportReport('XLSX'))

    await waitFor(() => expect(result.current.isSuccess).toBe(true))
    const [, filename] = vi.mocked(download.downloadBlob).mock.calls[0]
    expect(filename).toMatch(/\.xlsx$/)
  })

  it('surfaces a normalised error message on failure', async () => {
    vi.mocked(reportingService.export).mockRejectedValue({
      code: 'HTTP_ERROR',
      message: 'Server exploded',
      status: 500,
    })

    const { result } = renderHook(() => useReportExport('ATTENDANCE', 'attendance'), {
      wrapper: wrapper(),
    })

    act(() => result.current.exportReport('CSV'))

    await waitFor(() => expect(result.current.errorMessage).toBe('Server exploded'))
    expect(download.downloadBlob).not.toHaveBeenCalled()
    // A failed export must not report success.
    expect(result.current.isSuccess).toBe(false)
  })

  it('falls back to a generic message for a non-ApiError', async () => {
    vi.mocked(reportingService.export).mockRejectedValue(new Error('boom'))

    const { result } = renderHook(() => useReportExport('PRESENCE', 'presence'), {
      wrapper: wrapper(),
    })

    act(() => result.current.exportReport('CSV'))

    await waitFor(() => expect(result.current.errorMessage).toBeTruthy())
    expect(result.current.errorMessage).toMatch(/export failed/i)
  })
})
