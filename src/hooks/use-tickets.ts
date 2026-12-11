import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ticketService } from '@/services/ticket-service'
import type { ApiError } from '@/types/api'
import type {
  CreateTicketPayload,
  CreateTicketResponse,
  EmergencyTicket,
  TicketFilters,
} from '@/types/ticket'

/** GET /tickets with optional filters. */
export function useTickets(filters?: TicketFilters) {
  return useQuery<EmergencyTicket[]>({
    queryKey: ['tickets', filters ?? {}],
    queryFn: () => ticketService.list(filters),
  })
}

/** POST /tickets — create an emergency leave request. */
export function useCreateTicket() {
  const queryClient = useQueryClient()
  return useMutation<CreateTicketResponse, ApiError, CreateTicketPayload>({
    mutationFn: (payload) => ticketService.create(payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['tickets'] }),
  })
}

/** POST /tickets/{id}/approve (admin). */
export function useApproveTicket() {
  const queryClient = useQueryClient()
  return useMutation<void, ApiError, string>({
    mutationFn: (id) => ticketService.approve(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['tickets'] }),
  })
}

/** POST /tickets/{id}/reject (admin). */
export function useRejectTicket() {
  const queryClient = useQueryClient()
  return useMutation<void, ApiError, string>({
    mutationFn: (id) => ticketService.reject(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['tickets'] }),
  })
}

/** POST /tickets/{id}/cancel (member). */
export function useCancelTicket() {
  const queryClient = useQueryClient()
  return useMutation<void, ApiError, string>({
    mutationFn: (id) => ticketService.cancel(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['tickets'] }),
  })
}
