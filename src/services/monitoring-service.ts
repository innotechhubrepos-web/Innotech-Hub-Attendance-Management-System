import { api } from '@/lib/api'
import {
  aggregateEventMonitoring,
  buildPresenceTimeline,
  groupPresenceByStatus,
  latestEventPerParticipant,
  eventTime,
  mapStatusToPresenceState,
  toParticipantPresence,
  type AggregationOptions,
  type ContractPresenceEvent,
} from '@/lib/presence-aggregation'
import type {
  EventMonitoring,
  MonitoringSummary,
  PresenceEvent,
  PresenceHistory,
  TimelineEvent,
} from '@/types/monitoring'

/**
 * Presence monitoring API — contract endpoints only (API_contract.md):
 *   1. POST /presence/location      submit a GPS heartbeat (member)
 *   2. GET  /presence/{attendanceId} presence history for one attendance
 *   3. GET  /presence                list presence events with filters
 *
 * There is no aggregate endpoint, so counts/groupings/timelines are derived on
 * the client (lib/presence-aggregation.ts, unit-tested).
 *
 * `listPresenceEvents` is the primitive: callers fetch ONCE and derive every
 * view from that single payload. The aggregate helpers below are retained for
 * compatibility but each performs its own request — prefer the primitive.
 * See docs/BACKEND_REQUIREMENTS.md §7 for the server-side fix.
 */

/** Unwrap `{ success, data }` or a bare array, tolerating a single object. */
function toEventArray(payload: unknown): ContractPresenceEvent[] {
  const body = payload as { data?: unknown } | unknown
  const data = (body as { data?: unknown })?.data ?? body

  if (Array.isArray(data)) return data as ContractPresenceEvent[]
  if (data && typeof data === 'object') return [data as ContractPresenceEvent]
  return []
}

export const monitoringService = {
  /**
   * GET /presence?event_id= — raw presence events for a session.
   * The single source every monitoring view should be derived from.
   */
  async listPresenceEvents(
    eventId: string,
    params?: { volunteer_id?: string },
  ): Promise<ContractPresenceEvent[]> {
    const { data } = await api.get<unknown>('/presence', {
      params: { event_id: eventId, ...params },
    })
    return toEventArray(data)
  },

  /** GET /presence/{attendanceId} — presence history for one attendance record. */
  async getParticipantPresenceHistory(attendanceId: string): Promise<PresenceHistory> {
    const { data } = await api.get<unknown>(`/presence/${attendanceId}`)
    const events = toEventArray(data)

    const timeline = buildPresenceTimeline(events)
    const latest = [...latestEventPerParticipant(events).values()][0]
    const currentState = latest ? mapStatusToPresenceState(latest.status) : 'unknown'

    const times = events.map(eventTime).filter(Boolean).sort()
    const first = times[0]
    const last = times[times.length - 1]
    const totalPresent =
      first && last
        ? Math.max(0, Math.floor((new Date(last).getTime() - new Date(first).getTime()) / 1000))
        : 0

    return {
      participant: latest
        ? toParticipantPresence(latest)
        : {
            user_id: attendanceId,
            user_name: `Participant ${attendanceId.slice(0, 8)}`,
            status: 'unknown',
            check_in_time: '',
            is_verified: false,
          },
      timeline,
      current_state: currentState,
      total_present_duration_seconds: totalPresent,
      last_update_time: last ?? new Date().toISOString(),
    }
  },

  /**
   * POST /presence/location — submit a GPS heartbeat.
   * Called by the member's device while a session is active; this is what
   * gives the admin dashboard anything to display beyond the check-in itself.
   */
  async submitLocationUpdate(
    attendanceId: string,
    payload: {
      latitude: number
      longitude: number
      accuracy: number
      provider: 'gps' | 'network'
      captured_at: string
    },
  ): Promise<PresenceEvent> {
    const { data } = await api.post<PresenceEvent>('/presence/location', {
      attendance_id: attendanceId,
      ...payload,
    })
    return data
  },

  /* ── Compatibility wrappers ───────────────────────────────────────────
     Each issues its own request. Prefer listPresenceEvents + the pure
     aggregation helpers so one poll serves the whole dashboard.          */

  /** @deprecated Fetch once with listPresenceEvents and aggregate locally. */
  async getEventMonitoring(
    eventId: string,
    options?: AggregationOptions,
  ): Promise<EventMonitoring> {
    return aggregateEventMonitoring(eventId, await this.listPresenceEvents(eventId), options)
  },

  /** @deprecated Fetch once with listPresenceEvents and aggregate locally. */
  async getMonitoringSummary(
    eventId: string,
    options?: AggregationOptions,
  ): Promise<MonitoringSummary> {
    return groupPresenceByStatus(await this.listPresenceEvents(eventId), options)
  },

  /** @deprecated Fetch once with listPresenceEvents and aggregate locally. */
  async getMonitoringTimeline(
    eventId: string,
    params?: { skip?: number; limit?: number; user_id?: string },
  ): Promise<{ data: TimelineEvent[]; total: number }> {
    const events = await this.listPresenceEvents(eventId, { volunteer_id: params?.user_id })
    const timeline = buildPresenceTimeline(events)
    const skip = params?.skip ?? 0
    const limit = params?.limit ?? 100
    return { data: timeline.slice(skip, skip + limit), total: timeline.length }
  },
}
