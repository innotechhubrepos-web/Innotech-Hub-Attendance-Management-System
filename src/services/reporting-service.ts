import { api } from '@/lib/api'
import type {
  ActivityStatistics,
  ApiEnvelope,
  AttendanceReport,
  EventReportItem,
  PresenceReport,
  ReportFormat,
  ReportType,
  VolunteerReportItem,
} from '@/types/reporting'

/**
 * Reporting API — per API_contract.md → Reports & Analytics (admin only).
 * JSON reports use the { success, message, data } envelope (unwrapped here);
 * exports return files (Blob). Only the endpoints the contract defines exist —
 * no async export, metrics, insights, or /exports/* polling.
 */
export const reportingService = {
  /** GET /reports/attendance → aggregate attendance stats (filters: event_id, from, to). */
  async attendance(params?: { event_id?: string; from?: string; to?: string }): Promise<AttendanceReport> {
    const { data } = await api.get<ApiEnvelope<AttendanceReport>>('/reports/attendance', { params })
    return data.data
  },

  /** GET /reports/presence → presence-monitoring stats (event_id required). */
  async presence(eventId: string): Promise<PresenceReport> {
    const { data } = await api.get<ApiEnvelope<PresenceReport>>('/reports/presence', {
      params: { event_id: eventId },
    })
    return data.data
  },

  /** GET /reports/volunteers → per-volunteer participation stats. */
  async volunteers(params?: { event_id?: string; user_id?: string }): Promise<VolunteerReportItem[]> {
    const { data } = await api.get<ApiEnvelope<VolunteerReportItem[]>>('/reports/volunteers', { params })
    return data.data
  },

  /** GET /reports/events → per-event summary stats. */
  async events(): Promise<EventReportItem[]> {
    const { data } = await api.get<ApiEnvelope<EventReportItem[]>>('/reports/events')
    return data.data
  },

  /** GET /reports/export?report=&format=&event_id= → synchronous CSV/XLSX file. */
  async export(report: ReportType, format: ReportFormat, eventId?: string): Promise<Blob> {
    const params: Record<string, string> = { report, format }
    if (eventId) {
      params.event_id = eventId
    }
    const { data } = await api.get('/reports/export', {
      params,
      responseType: 'blob',
    })
    return data as Blob
  },

  /** GET /reports/attendance.xlsx?session_id= → Phase-1 Excel workbook (Blob). */
  async attendanceXlsx(sessionId: string): Promise<Blob> {
    const { data } = await api.get('/reports/attendance.xlsx', {
      params: { session_id: sessionId },
      responseType: 'blob',
    })
    return data as Blob
  },

  /** GET /reports/activities.xlsx → Excel blob for all activities with optional filters. */
  async activitiesXlsx(params?: {
    event_id?: string
    category?: string
    priority?: string
    status?: string
    assigned_member?: string
    review_status?: string
  }): Promise<Blob> {
    const { data } = await api.get('/reports/activities.xlsx', { params, responseType: 'blob' })
    return data as Blob
  },

  /** GET /reports/activities/{activityId}.xlsx → Excel blob for a single activity. */
  async activityXlsx(activityId: string): Promise<Blob> {
    const { data } = await api.get(`/reports/activities/${activityId}.xlsx`, {
      responseType: 'blob',
    })
    return data as Blob
  },

  /** GET /reports/activity-statistics → aggregate counts by assignment status. */
  async activityStatistics(): Promise<ActivityStatistics> {
    const { data } = await api.get<ApiEnvelope<ActivityStatistics>>('/reports/activity-statistics')
    return data.data
  },
}
