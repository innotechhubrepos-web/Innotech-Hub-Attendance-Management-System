import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { blocksService } from '@/services/blocks-service'
import type { ApiError } from '@/types/api'
import type {
  BlockDetail,
  BlockFilters,
  BlockListItem,
  MyBlockStatus,
  RemoveBlockRequest,
  RemoveBlockResponse,
} from '@/types/blocks'

/**
 * Volunteer Blocking hooks — per API_contract.md → Volunteer Blocking (Phase 2).
 */

const blockKeys = {
  all: ['blocks'] as const,
  me: () => [...blockKeys.all, 'me'] as const,
  lists: () => [...blockKeys.all, 'list'] as const,
  list: (filters?: BlockFilters) => [...blockKeys.lists(), filters ?? {}] as const,
  details: () => [...blockKeys.all, 'detail'] as const,
  detail: (id: string) => [...blockKeys.details(), id] as const,
}

/** GET /blocks/me — authenticated volunteer's current block status. */
export function useMyBlockStatus(options?: { enabled?: boolean }) {
  return useQuery<MyBlockStatus | null>({
    queryKey: blockKeys.me(),
    queryFn: () => blocksService.me(),
    staleTime: 60000,
    ...options,
  })
}

/** GET /blocks — admin list of blocked volunteers (filters: status, volunteer_id). */
export function useBlocks(filters?: BlockFilters, options?: { enabled?: boolean }) {
  return useQuery<BlockListItem[]>({
    queryKey: blockKeys.list(filters),
    queryFn: () => blocksService.list(filters),
    staleTime: 30000,
    ...options,
  })
}

/** GET /blocks/{blockId} — admin block detail. */
export function useBlockDetail(blockId: string | undefined, options?: { enabled?: boolean }) {
  return useQuery<BlockDetail>({
    queryKey: blockKeys.detail(blockId ?? ''),
    queryFn: () => blocksService.get(blockId as string),
    enabled: !!blockId && (options?.enabled !== false),
    staleTime: 30000,
  })
}

/** POST /blocks/{blockId}/remove — admin removes an active block. */
export function useRemoveBlock() {
  const queryClient = useQueryClient()
  return useMutation<
    RemoveBlockResponse,
    ApiError,
    { blockId: string; payload: RemoveBlockRequest }
  >({
    mutationFn: ({ blockId, payload }) => blocksService.remove(blockId, payload),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: blockKeys.lists() })
      queryClient.invalidateQueries({ queryKey: blockKeys.detail(variables.blockId) })
      queryClient.invalidateQueries({ queryKey: blockKeys.me() })
    },
  })
}
