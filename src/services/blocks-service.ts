import { api } from '@/lib/api'
import type {
  BlockDetail,
  BlockFilters,
  BlockListItem,
  MyBlockStatus,
  RemoveBlockRequest,
  RemoveBlockResponse,
} from '@/types/blocks'
import type { ApiEnvelope } from '@/types/reporting'

/**
 * Volunteer Blocking API — per API_contract.md → Volunteer Blocking (Phase 2).
 *
 * All four endpoints use the { success, message, data } envelope; the JSON
 * responses are unwrapped here.
 *
 * Contract specifies the /blocks/me data shape and the /blocks/{blockId}/remove
 * request/response fully. The exact list-item and detail shapes are not
 * enumerated; the service returns whatever the server sends under `data`, and
 * the list unwrap tolerates both `data: [...]` and `data: { items: [...] }`
 * (both patterns exist elsewhere in this codebase).
 */
export const blocksService = {
  /** GET /blocks/me → authenticated volunteer's current block status (member). */
  async me(): Promise<MyBlockStatus | null> {
    const { data } = await api.get<ApiEnvelope<MyBlockStatus | null>>('/blocks/me')
    return data.data ?? null
  },

  /** GET /blocks → list blocked volunteers (admin). Filters: status, volunteer_id. */
  async list(filters?: BlockFilters): Promise<BlockListItem[]> {
    const { data } = await api.get<
      ApiEnvelope<BlockListItem[] | { items: BlockListItem[] }>
    >('/blocks', { params: filters })
    const payload = data.data
    if (Array.isArray(payload)) return payload
    return payload?.items ?? []
  },

  /** GET /blocks/{blockId} → complete block detail (admin). */
  async get(blockId: string): Promise<BlockDetail> {
    const { data } = await api.get<ApiEnvelope<BlockDetail>>(`/blocks/${blockId}`)
    return data.data
  },

  /** POST /blocks/{blockId}/remove → remove an active block (admin). */
  async remove(blockId: string, payload: RemoveBlockRequest): Promise<RemoveBlockResponse> {
    const { data } = await api.post<RemoveBlockResponse>(
      `/blocks/${blockId}/remove`,
      payload,
    )
    return data
  },
}
