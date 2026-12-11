import { useQuery } from '@tanstack/react-query'
import { checkBackendConnectivity, type ConnectivityResult } from '@/services/health-service'

export const backendHealthQueryKey = ['backend', 'connectivity'] as const

export interface UseBackendHealthOptions {
  /** Poll interval in ms. Omit for a one-shot check. */
  refetchInterval?: number
  enabled?: boolean
}

/**
 * Connectivity/CORS status for the configured backend.
 *
 * `checkBackendConnectivity` resolves rather than throws on failure, so this
 * query is effectively always successful — read `data.status`, not `isError`.
 * Retry is disabled because a retried probe would report the state of the
 * retry policy rather than the state of the backend.
 */
export function useBackendHealth(options: UseBackendHealthOptions = {}) {
  return useQuery<ConnectivityResult>({
    queryKey: backendHealthQueryKey,
    queryFn: checkBackendConnectivity,
    retry: false,
    refetchOnWindowFocus: false,
    // A probe result is only meaningful when fresh.
    staleTime: 0,
    gcTime: 0,
    refetchInterval: options.refetchInterval,
    enabled: options.enabled ?? true,
  })
}
