import { useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  CheckCircle,
  Clock,
  HelpCircle,
  RefreshCw,
  Search,
  X,
} from 'lucide-react'
import { usePresenceMonitoring } from '@/hooks/use-monitoring'
import { useEvent } from '@/hooks/use-events'
import { PageHeader } from '@/pages/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { FullPageSpinner } from '@/components/common/FullPageSpinner'
import { ParticipantPresenceCard } from '@/components/monitoring/ParticipantPresenceCard'
import { PresenceTimeline } from '@/components/monitoring/PresenceTimeline'
import { formatPresenceDuration } from '@/lib/monitoring-utils'
import type { MonitoringHealth } from '@/lib/presence-aggregation'
import type { ParticipantPresence } from '@/types/monitoring'

const HEALTH_STYLE: Record<MonitoringHealth, { label: string; className: string }> = {
  healthy: { label: 'Healthy', className: 'bg-green-100 text-green-800' },
  warning: { label: 'Needs attention', className: 'bg-amber-100 text-amber-800' },
  critical: { label: 'Critical', className: 'bg-red-100 text-red-800' },
}

/**
 * Administrator presence monitoring.
 *
 * All three views (counts, groups, timeline) come from a single presence poll —
 * see usePresenceMonitoring. The session's own record is fetched separately for
 * its name and scheduled window; that is different data, not a duplicate poll,
 * and it is cached rather than polled.
 */
export function AdminMonitoringPage() {
  const { eventId } = useParams<{ eventId: string }>()
  const [activeTab, setActiveTab] = useState<'overview' | 'timeline' | 'details'>('overview')
  const [search, setSearch] = useState('')

  const eventQuery = useEvent(eventId ?? null)
  const session = eventQuery.data

  const {
    monitoring,
    summary,
    timeline,
    alerts,
    health,
    isPending,
    isError,
    isFetching,
    hasData,
    lastUpdatedAt,
    refresh,
  } = usePresenceMonitoring(eventId ?? null, {
    eventName: session?.title,
    startTime: session?.start_time,
    endTime: session?.end_time,
    staleAfterSeconds: session?.gps_update_interval
      ? session.gps_update_interval * 3
      : undefined,
  })

  const filterParticipants = useMemo(() => {
    const term = search.trim().toLowerCase()
    return (people: ParticipantPresence[]) =>
      term ? people.filter((p) => p.user_name.toLowerCase().includes(term)) : people
  }, [search])

  if (!eventId) {
    return (
      <div className="space-y-4">
        <PageHeader title="Monitoring" description="No session selected." />
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription>A session id is required to monitor presence.</AlertDescription>
        </Alert>
      </div>
    )
  }

  // Only block on the very first load. Once data exists it stays on screen
  // through later failures — a live dashboard that blanks on a dropped poll is
  // worse than one showing a clearly-timestamped previous reading.
  if (isPending && !hasData) {
    return <FullPageSpinner label="Loading monitoring data…" />
  }

  if (isError && !hasData) {
    return (
      <div className="space-y-4">
        <BackToSession eventId={eventId} />
        <PageHeader title="Monitoring" description="Unable to load monitoring data." />
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription className="flex flex-wrap items-center gap-3">
            <span>Failed to load presence information.</span>
            <Button variant="outline" size="sm" onClick={refresh}>
              Retry
            </Button>
          </AlertDescription>
        </Alert>
      </div>
    )
  }

  if (!monitoring || !summary) return null

  const progressPercent = monitoring.expected_duration_seconds
    ? Math.min((monitoring.elapsed_seconds / monitoring.expected_duration_seconds) * 100, 100)
    : 0

  const groups = [
    {
      key: 'present',
      title: 'Present',
      icon: CheckCircle,
      tone: 'text-green-600',
      people: summary.present,
      empty: 'No participants currently inside the boundary.',
    },
    {
      key: 'temporarily_absent',
      title: 'Temporarily outside',
      icon: Clock,
      tone: 'text-amber-600',
      people: summary.temporarily_absent,
      empty: 'Nobody is outside the boundary.',
    },
    {
      key: 'awaiting_action',
      title: 'Awaiting action',
      icon: AlertTriangle,
      tone: 'text-red-600',
      people: summary.awaiting_action,
      empty: 'No participants need attention.',
    },
    {
      key: 'completed',
      title: 'Completed',
      icon: CheckCircle,
      tone: 'text-blue-600',
      people: summary.completed,
      empty: 'No participants have completed yet.',
    },
  ] as const

  return (
    <div className="space-y-6">
      <BackToSession eventId={eventId} />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <PageHeader
          title={`Monitoring: ${monitoring.event_name}`}
          description="Live presence during the session. The backend decides every attendance outcome."
        />
        <div className="flex items-center gap-3">
          <p className="text-xs text-muted-foreground" role="status" aria-live="polite">
            {isFetching
              ? 'Updating…'
              : lastUpdatedAt
                ? `Updated ${lastUpdatedAt.toLocaleTimeString()}`
                : ''}
          </p>
          <Button variant="outline" size="sm" onClick={refresh} disabled={isFetching}>
            <RefreshCw
              className={`mr-2 h-4 w-4 ${isFetching ? 'animate-spin' : ''}`}
              aria-hidden="true"
            />
            Refresh
          </Button>
        </div>
      </div>

      {/* A failed poll while data is on screen: warn, keep the data. */}
      {isError && hasData && (
        <Alert variant="warning">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription className="flex flex-wrap items-center gap-3">
            <span>
              Could not refresh presence data. Showing the last successful reading
              {lastUpdatedAt ? ` from ${lastUpdatedAt.toLocaleTimeString()}` : ''}.
            </span>
            <Button variant="outline" size="sm" onClick={refresh}>
              Retry
            </Button>
          </AlertDescription>
        </Alert>
      )}

      {/* Derived alerts — an empty list genuinely means nothing needs attention. */}
      {alerts.length > 0 && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription>
            <ul className="space-y-1">
              {alerts.map((alert) => (
                <li key={alert}>{alert}</li>
              ))}
            </ul>
          </AlertDescription>
        </Alert>
      )}

      {/* Progress */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Session progress</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <div className="flex justify-between text-sm">
            <span className="text-muted-foreground">Elapsed</span>
            <span className="font-medium">
              {formatPresenceDuration(monitoring.elapsed_seconds)}
            </span>
          </div>
          <div
            className="h-2 w-full overflow-hidden rounded-full bg-muted"
            role="progressbar"
            aria-valuenow={Math.round(progressPercent)}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="Session progress"
          >
            <div className="h-full bg-primary transition-all" style={{ width: `${progressPercent}%` }} />
          </div>
          <p className="text-xs text-muted-foreground">
            {monitoring.expected_duration_seconds
              ? `${progressPercent.toFixed(0)}% of the scheduled duration`
              : 'Scheduled duration unavailable.'}
          </p>
        </CardContent>
      </Card>

      {/* Counts */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-5">
        <StatTile label="Participants" value={monitoring.total_participants} />
        <StatTile label="Present" value={monitoring.present_count} accent="text-green-600" />
        <StatTile label="Outside" value={monitoring.absent_count} accent="text-amber-600" />
        <StatTile
          label="Awaiting action"
          value={monitoring.awaiting_action_count}
          accent="text-red-600"
        />
        <StatTile label="Completed" value={monitoring.completed_count} accent="text-blue-600" />
      </div>

      {/* Tabs */}
      <div className="flex gap-2 border-b" role="tablist" aria-label="Monitoring views">
        {(['overview', 'timeline', 'details'] as const).map((tab) => (
          <button
            key={tab}
            role="tab"
            aria-selected={activeTab === tab}
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2 text-sm font-medium transition-colors ${
              activeTab === tab
                ? '-mb-[2px] border-b-2 border-primary text-primary'
                : 'text-muted-foreground hover:text-foreground'
            }`}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </div>

      {activeTab === 'overview' && (
        <div className="space-y-4">
          <div className="flex flex-col gap-2 sm:max-w-sm">
            <Label htmlFor="participant-search">Search participants</Label>
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground"
                aria-hidden="true"
              />
              <Input
                id="participant-search"
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by name…"
                className="pl-8"
              />
              {search && (
                <button
                  type="button"
                  onClick={() => setSearch('')}
                  aria-label="Clear participant search"
                  className="absolute right-2 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                >
                  <X className="h-4 w-4" aria-hidden="true" />
                </button>
              )}
            </div>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            {groups.map((group) => {
              const people = filterParticipants([...group.people])
              return (
                <section key={group.key} aria-label={group.title}>
                  <h3 className="mb-3 flex items-center gap-2 font-semibold">
                    <group.icon className={`h-5 w-5 ${group.tone}`} aria-hidden="true" />
                    {group.title} ({people.length})
                  </h3>
                  <div className="grid gap-2">
                    {people.length === 0 ? (
                      <p className="text-sm text-muted-foreground">
                        {search ? 'No matching participants.' : group.empty}
                      </p>
                    ) : (
                      people.map((p) => (
                        <ParticipantPresenceCard key={p.user_id} presence={p} showAction={false} />
                      ))
                    )}
                  </div>
                </section>
              )
            })}
          </div>
        </div>
      )}

      {activeTab === 'timeline' && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Presence timeline</CardTitle>
          </CardHeader>
          <CardContent>
            <PresenceTimeline events={timeline} maxItems={20} showLoadMore isLoading={isFetching} />
          </CardContent>
        </Card>
      )}

      {activeTab === 'details' && (
        <Card>
          <CardContent className="space-y-2 pt-6 text-sm">
            <DetailRow label="Session ID" value={monitoring.event_id} mono />
            <DetailRow label="Status" value={monitoring.status} />
            <div className="flex justify-between gap-4">
              <span className="text-muted-foreground">Monitoring health</span>
              <Badge className={HEALTH_STYLE[health].className}>{HEALTH_STYLE[health].label}</Badge>
            </div>
            <DetailRow
              label="Last update"
              value={lastUpdatedAt ? lastUpdatedAt.toLocaleTimeString() : 'Never'}
            />
            <DetailRow label="Presence records" value={String(timeline.length)} />
            <p className="flex items-start gap-2 border-t pt-3 text-xs text-muted-foreground">
              <HelpCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              Health is derived from the presence records above — participants who stop reporting
              raise it to Needs attention or Critical. It is an operational hint, not an attendance
              decision.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

function BackToSession({ eventId }: { eventId: string }) {
  return (
    <Button asChild variant="ghost" size="sm" className="gap-2">
      <Link to={`/admin/events/${eventId}`}>
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Back to session
      </Link>
    </Button>
  )
}

function StatTile({ label, value, accent }: { label: string; value: number; accent?: string }) {
  return (
    <div className="rounded-lg border bg-card p-4">
      <p className="text-sm font-medium text-muted-foreground">{label}</p>
      <p className={`text-2xl font-bold ${accent ?? ''}`}>{value}</p>
    </div>
  )
}

function DetailRow({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="flex justify-between gap-4">
      <span className="text-muted-foreground">{label}</span>
      <span className={mono ? 'font-mono text-xs' : 'font-medium'}>{value}</span>
    </div>
  )
}
