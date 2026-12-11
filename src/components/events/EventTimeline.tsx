import { CalendarDays, CheckCircle2, Clock, Flag, LogIn } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatEventDateTime } from '@/lib/event-utils'
import {
  buildEventTimeline,
  summariseAttendance,
  type TimelineEntry,
  type TimelineEntryKind,
} from '@/lib/event-detail-utils'
import type { EventDetail } from '@/types/event'

/** Icon per entry kind — presentation only, so it lives with the component. */
const KIND_ICON: Record<TimelineEntryKind, typeof Clock> = {
  created: Flag,
  start: CalendarDays,
  end: CalendarDays,
  'check-in': LogIn,
}

const TONE_CLASS: Record<TimelineEntry['tone'], string> = {
  default: 'bg-primary/10 text-primary',
  success: 'bg-success/10 text-success',
  muted: 'bg-muted text-muted-foreground',
}

/**
 * Chronological timeline for a session, built only from fields the contract
 * returns on GET /sessions/{id}. See buildEventTimeline for why nothing is
 * inferred beyond ordering.
 */
export function EventTimeline({ event }: { event: EventDetail }) {
  const entries = buildEventTimeline(event)

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          <Clock className="h-5 w-5" aria-hidden="true" />
          Timeline
        </CardTitle>
      </CardHeader>
      <CardContent>
        {entries.length === 0 ? (
          <p className="text-sm text-muted-foreground">No timeline events yet.</p>
        ) : (
          <ol className="relative space-y-4 border-l pl-6">
            {entries.map((entry) => {
              const Icon = KIND_ICON[entry.kind]
              return (
                <li key={entry.id} className="relative">
                  <span
                    className={`absolute -left-[2.1rem] flex h-6 w-6 items-center justify-center rounded-full ring-4 ring-card ${TONE_CLASS[entry.tone]}`}
                  >
                    <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                  </span>
                  <div className="space-y-0.5">
                    <p className="text-sm font-medium">{entry.title}</p>
                    {entry.detail && <p className="text-xs text-muted-foreground">{entry.detail}</p>}
                    <p className="text-xs text-muted-foreground">
                      <time dateTime={entry.at}>{formatEventDateTime(entry.at)}</time>
                    </p>
                  </div>
                </li>
              )
            })}
          </ol>
        )}
      </CardContent>
    </Card>
  )
}

/** Aggregate check-in outcomes for a session. */
export function AttendanceSummary({ event }: { event: EventDetail }) {
  const counts = summariseAttendance(event)

  const tiles = [
    { label: 'Check-ins', value: counts.total, accent: '' },
    { label: 'Present', value: counts.present, accent: 'text-success' },
    { label: 'Late', value: counts.late, accent: 'text-warning' },
    { label: 'Pending', value: counts.pending_verification, accent: 'text-info' },
    { label: 'Rejected', value: counts.rejected, accent: 'text-destructive' },
  ]

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
          Attendance summary
        </CardTitle>
      </CardHeader>
      <CardContent>
        <dl className="grid grid-cols-2 gap-3 sm:grid-cols-5">
          {tiles.map((tile) => (
            <div key={tile.label} className="rounded-lg border p-3">
              <dt className="text-xs text-muted-foreground">{tile.label}</dt>
              <dd className={`text-xl font-bold ${tile.accent}`}>{tile.value}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-3 text-xs text-muted-foreground">
          Counts are derived from the check-in records returned by the backend, which remains the
          authority on each outcome.
        </p>
      </CardContent>
    </Card>
  )
}
