/**
 * Emergency Ticket types — per API_contract.md → Emergency Tickets.
 * A volunteer requests permission to leave an active event; an admin approves
 * or rejects. Responses use the { success, message, data } envelope.
 *
 * ⚠️ The contract lists two status sets (module: PENDING/APPROVED/REJECTED/
 * CANCELLED/USED; "Status Enums": OPEN/APPROVED/REJECTED/CANCELLED/RESOLVED).
 * We accept the union of both plus any string and map unknowns gracefully.
 */

export type TicketStatus =
  | 'PENDING'
  | 'OPEN'
  | 'APPROVED'
  | 'REJECTED'
  | 'CANCELLED'
  | 'USED'
  | 'RESOLVED'

export interface ApiEnvelope<T> {
  success: boolean
  message: string
  data: T
}

/** Full ticket (GET /tickets, GET /tickets/{id}). Modeled from the DB schema; the contract is loose on this shape. */
export interface EmergencyTicket {
  id: string
  attendance_id: string
  event_id?: string
  user_id?: string
  volunteer_name?: string
  reason: string
  description?: string
  status: TicketStatus | string
  admin_notes?: string
  reviewed_by?: string
  reviewed_at?: string
  created_at: string
}

/** POST /tickets request body. */
export interface CreateTicketPayload {
  attendance_id: string
  reason: string
  description: string // max 100 chars per contract
}

/** POST /tickets response data. */
export interface CreateTicketResponse {
  ticket_id: string
  status: TicketStatus | string
}

/** Optional server-side filters for GET /tickets. */
export interface TicketFilters {
  event_id?: string
  volunteer_id?: string
  status?: TicketStatus
}
