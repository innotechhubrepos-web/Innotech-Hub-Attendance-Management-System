import { Link, useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, CalendarDays, FileBarChart, Radio, Timer, AlertCircle } from 'lucide-react'
import { useEvent } from '@/hooks/use-events'
import { useCloseEvent } from '@/hooks/use-event-mutation'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { FullPageSpinner } from '@/components/common/FullPageSpinner'
import { BoundaryPreview } from '@/components/events/BoundaryPreview'
import { AttendanceSummary, EventTimeline } from '@/components/events/EventTimeline'
import { SessionCheckInsTable } from '@/components/attendance/SessionCheckInsTable'
import { PageHeader } from '@/pages/PageHeader'
import {
  formatEventDate,
  formatEventTime,
  getEventStatusLabel,
  getEventStatusColor,
} from '@/lib/event-utils'

/**
 * Admin session detail — full config plus every check-in (GET /sessions/{id}).
 *
 * Status colours now come from lib/attendance-utils via SessionCheckInsTable
 * rather than a local map, so member and admin views cannot label the same
 * outcome differently.
 */
export function EventDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const eventQuery = useEvent(id ?? null)
  const closeEventMutation = useCloseEvent()

  function handleClose() {
    if (id && window.confirm('Close this session? Members will no longer be able to check in.')) {
      closeEventMutation.mutate(id)
    }
  }

  if (eventQuery.isLoading) {
    return <FullPageSpinner label="Loading session…" />
  }

  if (eventQuery.isError || !eventQuery.data) {
    return (
      <div className="space-y-4">
        <BackBar onBack={() => navigate('/admin/events')} />
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription>
            {eventQuery.isError ? 'Failed to load session. Please try again.' : 'Session not found.'}
          </AlertDescription>
        </Alert>
      </div>
    )
  }

  const event = eventQuery.data
  const records = event.attendance_records ?? []

  return (
    <div className="space-y-6">
      {/* Nav + actions */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b pb-4">
        <BackBar onBack={() => navigate('/admin/events')} />
        <div className="flex flex-wrap gap-2">
          {/* The monitoring route existed but nothing linked to it, so live
              presence was unreachable from the UI. */}
          <Button asChild variant="outline" size="sm">
            <Link to={`/admin/events/${event.id}/monitoring`}>
              <Radio className="mr-2 h-4 w-4" aria-hidden="true" />
              Live monitoring
            </Link>
          </Button>
          <Button asChild variant="outline" size="sm">
            <Link to={`/admin/events/${event.id}/report`}>
              <FileBarChart className="mr-2 h-4 w-4" aria-hidden="true" />
              Report
            </Link>
          </Button>
        </div>
      </div>

      <div className="flex justify-end">
        {event.status === 'open' && (
          <Button
            variant="destructive"
            size="sm"
            onClick={handleClose}
            disabled={closeEventMutation.isPending}
            loading={closeEventMutation.isPending}
          >
            Close session
          </Button>
        )}
      </div>

      {closeEventMutation.isError && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription>{closeEventMutation.error.message}</AlertDescription>
        </Alert>
      )}

      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <PageHeader title={event.title} description={event.purpose ?? 'No purpose provided.'} />
        <Badge className={getEventStatusColor(event.status)}>{getEventStatusLabel(event.status)}</Badge>
      </div>

      {/* Config grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-base">
              <CalendarDays className="h-5 w-5" aria-hidden="true" />
              Schedule
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <Row label="Date" value={formatEventDate(event.date)} />
            <Row label="Start" value={formatEventTime(event.start_time)} />
            <Row label="End" value={formatEventTime(event.end_time)} />
            <Row label="Grace period" value={`${event.grace_period_minutes} min`} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-base">
              <Timer className="h-5 w-5" aria-hidden="true" />
              Monitoring
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <Row label="GPS interval" value={`${event.gps_update_interval}s`} />
            <Row label="Outside grace" value={`${event.outside_grace_period}s`} />
            <Row label="Auto timeout" value={`${event.auto_timeout_minutes} min`} />
          </CardContent>
        </Card>
      </div>

      {/* Boundary — full visualisation, not just the type name */}
      <BoundaryPreview boundary={event.geojson} boundaryType={event.boundary_type} />

      {/* Attendance summary */}
      <AttendanceSummary event={event} />

      {/* Timeline */}
      <EventTimeline event={event} />

      {/* Check-ins — search, status filter, refresh and export */}
      <SessionCheckInsTable
        sessionId={event.id}
        sessionTitle={event.title}
        records={records}
        onRefresh={() => eventQuery.refetch()}
        isRefreshing={eventQuery.isFetching}
      />

      {/* Metadata */}
      <Card>
        <CardHeader>
          <CardTitle>Metadata</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          {event.created_at && <Row label="Created" value={formatEventDate(event.created_at)} />}
          {event.created_by && <Row label="Created by" value={event.created_by} mono />}
          <Row label="Session ID" value={event.id} mono />
          {/* State plainly why there is no Edit button, rather than leaving an
              administrator to hunt for one that does not exist. */}
          <p className="border-t pt-3 text-xs text-muted-foreground">
            Session details cannot be edited after creation — the API supports creating, viewing
            and closing sessions only. To correct a mistake, close this session and create a
            replacement.
          </p>
        </CardContent>
      </Card>
    </div>
  )
}

function BackBar({ onBack }: { onBack: () => void }) {
  return (
    <Button variant="ghost" size="sm" onClick={onBack} className="gap-2">
      <ArrowLeft className="h-4 w-4" />
      Back
    </Button>
  )
}

function Row({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="flex justify-between gap-4">
      <span className="text-muted-foreground">{label}</span>
      <span className={mono ? 'font-mono text-xs' : 'font-medium'}>{value}</span>
    </div>
  )
}
