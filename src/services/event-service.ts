import { api } from '@/lib/api'
import { parseResponse } from '@/lib/api-validation/parse-response'
import {
  closeEventResponseSchema,
  eventDetailSchema,
  eventListSchema,
  eventSchema,
} from '@/lib/api-validation/schemas/domain'
import type {
  CloseEventResponse,
  CreateEventRequest,
  Event,
  EventDetail,
  EventListResponse,
} from '@/types/event'

/**
 * Event ("session") API calls. Endpoint paths are `/sessions` per API_contract.md
 * (the contract uses /sessions even though the domain term is "event").
 *
 * The contract supports only create / list / detail / close — there is no
 * update, delete, stats, or attendees endpoint.
 *
 * Every response is validated at runtime: the numeric boundary/grace-period
 * fields feed check-in logic, so a malformed payload must fail here rather
 * than silently produce wrong attendance decisions.
 */
export const eventService = {
  /** GET /sessions → list sessions (backend scopes by role; bare array). */
  async listEvents(): Promise<EventListResponse> {
    const { data } = await api.get<unknown>('/sessions')
    return parseResponse(eventListSchema, data, 'GET /sessions') as EventListResponse
  },

  /** POST /sessions → create a session (admin only). */
  async createEvent(payload: CreateEventRequest): Promise<Event> {
    const { data } = await api.post<unknown>('/sessions', payload)
    return parseResponse(eventSchema, data, 'POST /sessions') as Event
  },

  /** GET /sessions/{id} → full config + all check-ins (admin only). */
  async getEvent(id: string): Promise<EventDetail> {
    const { data } = await api.get<unknown>(`/sessions/${id}`)
    return parseResponse(eventDetailSchema, data, `GET /sessions/${id}`) as EventDetail
  },

  /** PATCH /sessions/{id}/close → manually close an open session (admin only). */
  async closeEvent(id: string): Promise<CloseEventResponse> {
    const { data } = await api.patch<unknown>(`/sessions/${id}/close`)
    return parseResponse(
      closeEventResponseSchema,
      data,
      `PATCH /sessions/${id}/close`,
    ) as CloseEventResponse
  },
}
