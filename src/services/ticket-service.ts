import { api } from '@/lib/api'
import type {
  ApiEnvelope,
  CreateTicketPayload,
  CreateTicketResponse,
  EmergencyTicket,
  TicketFilters,
} from '@/types/ticket'

/**
 * Emergency Ticket API — per API_contract.md → Emergency Tickets.
 * JSON responses use the { success, message, data } envelope (unwrapped here).
 */
export const ticketService = {
  /** POST /tickets → create an emergency leave request (member). */
  async create(payload: CreateTicketPayload): Promise<CreateTicketResponse> {
    const { data } = await api.post<ApiEnvelope<CreateTicketResponse>>('/tickets', payload)
    return data.data
  },

  /** GET /tickets → list tickets (filters: event_id, volunteer_id, status). */
  async list(filters?: TicketFilters): Promise<EmergencyTicket[]> {
    const { data } = await api.get<ApiEnvelope<EmergencyTicket[]>>('/tickets', { params: filters })
    return data.data
  },

  /** GET /tickets/{id} → full ticket details. */
  async get(ticketId: string): Promise<EmergencyTicket> {
    const { data } = await api.get<ApiEnvelope<EmergencyTicket>>(`/tickets/${ticketId}`)
    return data.data
  },

  /** POST /tickets/{id}/approve (admin). */
  async approve(ticketId: string): Promise<void> {
    await api.post(`/tickets/${ticketId}/approve`)
  },

  /** POST /tickets/{id}/reject (admin). */
  async reject(ticketId: string): Promise<void> {
    await api.post(`/tickets/${ticketId}/reject`)
  },

  /** POST /tickets/{id}/cancel (member; PENDING only). */
  async cancel(ticketId: string): Promise<void> {
    await api.post(`/tickets/${ticketId}/cancel`)
  },
}
