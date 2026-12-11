import { useQuery } from '@tanstack/react-query'
import { useMemo } from 'react'
import { monitoringService } from '@/services/monitoring-service'
import {
  aggregateEventMonitoring,
  buildPresenceTimeline,
  derivePresenceAlerts,
  deriveMonitoringHealth,
  groupPresenceByStatus,
  type AggregationOptions,
  type ContractPresenceEvent,
  type MonitoringHealth,
} from '@/lib/presence-aggregation'
import type {
  EventMonitoring,
  MonitoringSummary,
  PresenceHistory,
  TimelineEvent,
} from '@/types/monitoring'

/** How often live monitoring re-polls while the tab is visible. */
export const MONITORING_REFRESH_INTERVAL = 15_000

/**
 * Data slightly older than one interval is still "fresh enough" — this stops a
 * remount from firing an extra request on top of the polling cadence.
 */
const MONITORING_STALE_TIME = MONITORING_REFRESH_INTERVAL - 1_000

export const presenceQueryKey = (eventId: string | null) => ['presence', eventId] as const

export interface UsePresenceMonitoringOptions extends AggregationOptions {
  /** Poll while mounted. Disable for a static, historical view. */
  autoRefresh?: boolean
}

export interface PresenceMonitoringResult {
  monitoring: EventMonitoring | null
  summary: MonitoringSummary | null
  timeline: TimelineEvent[]
  alerts: string[]
  health: MonitoringHealth
  events: ContractPresenceEvent[]
  isPending: boolean
  isError: boolean
  /** True during a background poll — used to show activity without a spinner. */
  isFetching: boolean
  /** Populated once data has ever loaded, even if the latest poll failed. */
  hasData: boolean
  lastUpdatedAt: Date | null
  refresh: () => void
}

/**
 * Everything the monitoring dashboard needs, from ONE request.
 *
 * Previously three hooks (`useEventMonitoring`, `useMonitoringSummary`,
 * `useMonitoringTimeline`) each polled `GET /presence?event_id=` separately and
 * aggregated the same payload differently — three times the traffic, and three
 * caches that could disagree with each other mid-poll.
 *
 * Refreshing uses React Query's own `refetchInterval` rather than a hand-rolled
 * `setTimeout`. The previous implementation listed the whole query object in an
 * effect's dependency array; that object is a new reference on every render, so
 * the timer was torn down and rebuilt on each one. `refetchInterval` also pauses
 * when the tab is hidden and de-duplicates in-flight requests for free.
 */
export function usePresenceMonitoring(
  eventId: string | null,
  options: UsePresenceMonitoringOptions = {},
): PresenceMonitoringResult {
  const { autoRefresh = true, ...aggregation } = options

  const query = useQuery<ContractPresenceEvent[]>({
    queryKey: presenceQueryKey(eventId),
    queryFn: () =>
      eventId
        ? monitoringService.listPresenceEvents(eventId)
        : Promise.reject(new Error('No event ID')),
    enabled: !!eventId,
    staleTime: MONITORING_STALE_TIME,
    refetchInterval: autoRefresh ? MONITORING_REFRESH_INTERVAL : false,
    // Live monitoring is worth catching up on when an operator returns to the
    // tab, unlike the rest of the app.
    refetchOnWindowFocus: true,
    // Keep the previous reading on screen while a poll is in flight or has
    // failed — blanking a live dashboard on a transient error is worse than
    // showing a value that is a few seconds old and labelled as such.
    placeholderData: (previous) => previous,
    retry: 2,
  })

  const events = useMemo(() => query.data ?? [], [query.data])

  // Compared by value: `now` is a Date, and a fresh instance each render would
  // defeat the memo. Only tests supply it.
  const nowMs = aggregation.now?.getTime()

  // Aggregation is memoised on the raw payload: polling every 15s must not
  // re-derive (and re-render) the whole dashboard on unrelated parent renders.
  const derived = useMemo(() => {
    if (!eventId || query.data === undefined) {
      return { monitoring: null, summary: null, timeline: [], alerts: [], health: 'healthy' as const }
    }
    const summary = groupPresenceByStatus(events, aggregation)
    return {
      monitoring: aggregateEventMonitoring(eventId, events, aggregation),
      summary,
      timeline: buildPresenceTimeline(events),
      alerts: derivePresenceAlerts(summary),
      health: deriveMonitoringHealth(summary),
    }
    // `aggregation` is spread from options and would be a new object every
    // render, so depend on its stable fields instead of its identity.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [
    eventId,
    events,
    query.data,
    aggregation.eventName,
    aggregation.startTime,
    aggregation.endTime,
    aggregation.staleAfterSeconds,
    nowMs,
  ])

  return {
    ...derived,
    events,
    isPending: query.isPending,
    isError: query.isError,
    isFetching: query.isFetching,
    hasData: query.data !== undefined,
    lastUpdatedAt: query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : null,
    refresh: () => void query.refetch(),
  }
}

/** Presence history for a single participant (GET /presence/{attendanceId}). */
export function useParticipantPresenceHistory(attendanceId: string | null) {
  return useQuery<PresenceHistory>({
    queryKey: ['participantPresence', attendanceId],
    queryFn: () =>
      attendanceId
        ? monitoringService.getParticipantPresenceHistory(attendanceId)
        : Promise.reject(new Error('Missing attendance ID')),
    enabled: !!attendanceId,
    staleTime: MONITORING_STALE_TIME,
  })
}
