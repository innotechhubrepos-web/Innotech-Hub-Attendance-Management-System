import { useQuery } from '@tanstack/react-query'
import { reportingService } from '@/services/reporting-service'
import type {
  AttendanceReport,
  EventReportItem,
  PresenceReport,
  VolunteerReportItem,
} from '@/types/reporting'

/** GET /reports/attendance → aggregate attendance stats for an event. */
export function useAttendanceReport(eventId: string | null) {
  return useQuery<AttendanceReport>({
    queryKey: ['reports', 'attendance', eventId],
    queryFn: () => reportingService.attendance({ event_id: eventId ?? undefined }),
    enabled: !!eventId,
  })
}

/** GET /reports/presence → presence stats for an event. */
export function usePresenceReport(eventId: string | null) {
  return useQuery<PresenceReport>({
    queryKey: ['reports', 'presence', eventId],
    queryFn: () => reportingService.presence(eventId ?? ''),
    enabled: !!eventId,
  })
}

/** GET /reports/volunteers → per-volunteer participation stats. */
export function useVolunteersReport(params?: { event_id?: string; user_id?: string }) {
  return useQuery<VolunteerReportItem[]>({
    queryKey: ['reports', 'volunteers', params ?? {}],
    queryFn: () => reportingService.volunteers(params),
  })
}

/** GET /reports/events → per-event summary stats. */
export function useEventsReport() {
  return useQuery<EventReportItem[]>({
    queryKey: ['reports', 'events'],
    queryFn: () => reportingService.events(),
  })
}
