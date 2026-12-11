import { QueryClient } from '@tanstack/react-query'

/**
 * Shared TanStack Query client. Server state (events, attendance, etc.) is
 * owned by the backend and cached here — see frontend_state_management.md.
 */
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
      staleTime: 30_000,
    },
    mutations: {
      retry: 0,
    },
  },
})
