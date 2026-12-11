/**
 * Volunteer Blocking types — per API_contract.md → Volunteer Blocking (Phase 2).
 *
 * JSON responses use the { success, message, data } envelope (unwrapped in the service).
 *
 * The contract fully specifies the /blocks/me response body and the
 * /blocks/{blockId}/remove request/response. It leaves the exact shape of the
 * admin list (/blocks) and detail (/blocks/{blockId}) responses unspecified;
 * this module models only the fields that can be safely inferred from the
 * contract (path parameter, filter parameters, and the /blocks/me data shape).
 *
 * Block Status enum (per contract): ACTIVE | COMPLETED | REMOVED.
 */

export type BlockStatus = 'ACTIVE' | 'COMPLETED' | 'REMOVED'

/**
 * GET /blocks/me → data envelope contents.
 * Exact shape per contract.
 */
export interface MyBlockStatus {
  status: BlockStatus
  blocked_events_remaining: number
  reason: string
  blocked_since: string // ISO 8601
}

/**
 * GET /blocks list item.
 * The contract does not enumerate list-item fields; we model the fields we can
 * confirm from the endpoint's path parameter (block_id), its filters
 * (volunteer_id, status), and the /blocks/me data shape.
 */
export interface BlockListItem {
  block_id: string
  volunteer_id: string
  status: BlockStatus
  reason?: string
  blocked_since?: string // ISO 8601
  blocked_events_remaining?: number
}

/**
 * GET /blocks/{blockId} detail.
 * The contract only says "complete block details"; we surface the same fields
 * as the list item and allow additional server-supplied context if present.
 */
export interface BlockDetail extends BlockListItem {
  removed_at?: string // ISO 8601
  removed_by?: string
  removal_reason?: string
}

/** Optional server-side filters for GET /blocks. */
export interface BlockFilters {
  status?: BlockStatus
  volunteer_id?: string
}

/** POST /blocks/{blockId}/remove request body. */
export interface RemoveBlockRequest {
  reason: string
}

/** POST /blocks/{blockId}/remove response. */
export interface RemoveBlockResponse {
  success: boolean
  message: string
}
