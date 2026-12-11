import { useMutation, useQueryClient } from '@tanstack/react-query'
import { eventService } from '@/services/event-service'
import type { ApiError } from '@/types/api'
import type { CloseEventResponse, CreateEventRequest, Event } from '@/types/event'

/** Create a session (POST /sessions). */
export function useCreateEvent() {
  const queryClient = useQueryClient()
  return useMutation<Event, ApiError, CreateEventRequest>({
    mutationFn: (values) => eventService.createEvent(values),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['events'] }),
  })
}

/** Close a session (PATCH /sessions/{id}/close). */
export function useCloseEvent() {
  const queryClient = useQueryClient()
  return useMutation<CloseEventResponse, ApiError, string>({
    mutationFn: (id) => eventService.closeEvent(id),
    onSuccess: (_res, id) => {
      queryClient.invalidateQueries({ queryKey: ['events'] })
      queryClient.invalidateQueries({ queryKey: ['event', id] })
    },
  })
}
