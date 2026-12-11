import { useEffect, useMemo, useState } from 'react'
import { AlertCircle, Search, X } from 'lucide-react'
import { useAttendanceHistory } from '@/hooks/use-attendance'
import { PageHeader } from '@/pages/PageHeader'
import { Pagination } from '@/components/common/Pagination'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  getAttendanceStatusLabel,
  getAttendanceStatusColor,
  formatAttendanceTime,
} from '@/lib/attendance-utils'
import {
  ATTENDANCE_PAGE_SIZE,
  ATTENDANCE_STATUSES,
  countAttendanceOutcomes,
  DEFAULT_ATTENDANCE_FILTERS,
  filterAttendanceHistory,
  hasActiveAttendanceFilters,
  type AttendanceFilterState,
} from '@/lib/attendance-filters'
import { paginate } from '@/lib/event-filters'
import type { AttendanceStatus } from '@/types/attendance'

/**
 * Member attendance history.
 *
 * Per API_contract.md — GET /attendance/history returns a bare array of
 * { session_id, session_title, check_in_time, final_status }. There is no
 * server-side query support, so search / filter / sort / pagination run
 * client-side via lib/attendance-filters.ts (unit-tested).
 */
export function MemberAttendanceHistoryPage() {
  const historyQuery = useAttendanceHistory()
  const [filters, setFilters] = useState<AttendanceFilterState>(DEFAULT_ATTENDANCE_FILTERS)
  const [page, setPage] = useState(1)

  const records = useMemo(() => historyQuery.data ?? [], [historyQuery.data])

  // Summary reflects the whole history, not the current filter — it is the
  // member's overall record, and would be misleading if it moved with a search.
  const stats = useMemo(() => countAttendanceOutcomes(records), [records])

  const visible = useMemo(() => filterAttendanceHistory(records, filters), [records, filters])
  const pageResult = useMemo(
    () => paginate(visible, page, ATTENDANCE_PAGE_SIZE),
    [visible, page],
  )

  // A filter change invalidates the current page number.
  useEffect(() => {
    setPage(1)
  }, [filters])

  const isFiltered = hasActiveAttendanceFilters(filters)

  function update(patch: Partial<AttendanceFilterState>) {
    setFilters((prev) => ({ ...prev, ...patch }))
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Attendance History"
        description="Your check-in records for all sessions."
      />

      {/* Summary */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        {(
          [
            ['Present', stats.present],
            ['Late', stats.late],
            ['Pending', stats.pending_verification],
            ['Rejected', stats.rejected],
          ] as const
        ).map(([label, value]) => (
          <Card key={label}>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium text-muted-foreground">{label}</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-2xl font-bold">{value}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Controls */}
      <div className="space-y-3">
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="space-y-1.5">
            <Label htmlFor="attendance-search">Search</Label>
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground"
                aria-hidden="true"
              />
              <Input
                id="attendance-search"
                type="search"
                value={filters.search}
                onChange={(e) => update({ search: e.target.value })}
                placeholder="Search by session…"
                className="pl-8"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="attendance-status">Outcome</Label>
            <Select
              value={filters.status}
              onValueChange={(value) => update({ status: value as AttendanceStatus | 'all' })}
            >
              <SelectTrigger id="attendance-status">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All outcomes</SelectItem>
                {ATTENDANCE_STATUSES.map((status) => (
                  <SelectItem key={status} value={status}>
                    {getAttendanceStatusLabel(status)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="attendance-sort">Sort</Label>
            <Select
              value={filters.sortDirection}
              onValueChange={(value) => update({ sortDirection: value as 'asc' | 'desc' })}
            >
              <SelectTrigger id="attendance-sort">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="desc">Newest first</SelectItem>
                <SelectItem value="asc">Oldest first</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <p className="text-sm text-muted-foreground" role="status" aria-live="polite">
            {isFiltered
              ? `Showing ${visible.length} of ${records.length} records`
              : `${records.length} record${records.length === 1 ? '' : 's'}`}
          </p>
          {isFiltered && (
            <Button variant="ghost" size="sm" onClick={() => setFilters(DEFAULT_ATTENDANCE_FILTERS)}>
              <X className="mr-1 h-3.5 w-3.5" aria-hidden="true" />
              Clear filters
            </Button>
          )}
        </div>
      </div>

      {/* Records — exhaustive states so a stalled query never renders a blank area. */}
      <Card>
        <CardHeader>
          <CardTitle>Check-in records</CardTitle>
          <CardDescription>Every session you have checked in to.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {historyQuery.isPending ? (
            <div className="space-y-2">
              {Array.from({ length: 4 }).map((_, i) => (
                <div key={i} className="h-10 animate-pulse rounded bg-muted" />
              ))}
            </div>
          ) : historyQuery.isError ? (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" aria-hidden="true" />
              <AlertDescription className="flex flex-wrap items-center gap-3">
                <span>Failed to load attendance history.</span>
                <Button variant="outline" size="sm" onClick={() => historyQuery.refetch()}>
                  Retry
                </Button>
              </AlertDescription>
            </Alert>
          ) : pageResult.items.length === 0 ? (
            <p className="py-6 text-center text-sm text-muted-foreground">
              {records.length === 0
                ? 'No attendance records yet. They appear here after you check in to a session.'
                : 'No records match these filters.'}
            </p>
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <caption className="sr-only">Your check-in records</caption>
                  <thead className="border-b bg-muted">
                    <tr>
                      <th scope="col" className="px-4 py-2 text-left font-medium">
                        Session
                      </th>
                      <th scope="col" className="px-4 py-2 text-left font-medium">
                        Check-in time
                      </th>
                      <th scope="col" className="px-4 py-2 text-left font-medium">
                        Outcome
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {pageResult.items.map((record) => (
                      <tr
                        key={`${record.session_id}-${record.check_in_time}`}
                        className="border-b hover:bg-muted/50"
                      >
                        <td className="px-4 py-2 font-medium">{record.session_title}</td>
                        <td className="px-4 py-2">{formatAttendanceTime(record.check_in_time)}</td>
                        <td className="px-4 py-2">
                          <Badge className={getAttendanceStatusColor(record.final_status)}>
                            {getAttendanceStatusLabel(record.final_status)}
                          </Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <Pagination
                page={pageResult.page}
                totalPages={pageResult.totalPages}
                totalItems={pageResult.totalItems}
                pageSize={pageResult.pageSize}
                hasPrevious={pageResult.hasPrevious}
                hasNext={pageResult.hasNext}
                onPageChange={setPage}
                itemLabel="record"
              />
            </>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
