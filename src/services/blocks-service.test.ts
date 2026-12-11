/**
 * blocksService — per API_contract.md → Volunteer Blocking (Phase 2).
 * Verifies path, method, payload shape, and envelope unwrapping for all
 * four endpoints.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { blocksService } from './blocks-service'
import { api } from '@/lib/api'
import type { MyBlockStatus, BlockListItem, BlockDetail } from '@/types/blocks'

vi.mock('@/lib/api', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
}))

describe('blocksService', () => {
  beforeEach(() => vi.clearAllMocks())

  describe('me (GET /blocks/me)', () => {
    it('unwraps the envelope and returns the MyBlockStatus data', async () => {
      const mockData: MyBlockStatus = {
        status: 'ACTIVE',
        blocked_events_remaining: 2,
        reason: 'Unauthorized venue exit',
        blocked_since: '2026-08-15T10:20:00Z',
      }
      vi.mocked(api.get).mockResolvedValue({
        data: { success: true, message: 'Block status retrieved successfully.', data: mockData },
      })

      const result = await blocksService.me()

      expect(api.get).toHaveBeenCalledWith('/blocks/me')
      expect(result).toEqual(mockData)
    })

    it('returns null when the server sends no active block (data null)', async () => {
      vi.mocked(api.get).mockResolvedValue({
        data: { success: true, message: 'No active block.', data: null },
      })
      const result = await blocksService.me()
      expect(result).toBeNull()
    })
  })

  describe('list (GET /blocks)', () => {
    it('calls /blocks with filters and unwraps { data: { items } }', async () => {
      const items: BlockListItem[] = [
        {
          block_id: 'blk-1',
          volunteer_id: 'usr-1',
          status: 'ACTIVE',
          reason: 'No-show',
          blocked_since: '2026-08-01T00:00:00Z',
          blocked_events_remaining: 3,
        },
      ]
      vi.mocked(api.get).mockResolvedValue({
        data: { success: true, message: 'ok', data: { items } },
      })

      const result = await blocksService.list({ status: 'ACTIVE' })

      expect(api.get).toHaveBeenCalledWith('/blocks', { params: { status: 'ACTIVE' } })
      expect(result).toEqual(items)
    })

    it('also unwraps a bare array under data', async () => {
      const items: BlockListItem[] = [
        { block_id: 'blk-2', volunteer_id: 'usr-2', status: 'REMOVED' },
      ]
      vi.mocked(api.get).mockResolvedValue({
        data: { success: true, message: 'ok', data: items },
      })

      const result = await blocksService.list()

      expect(api.get).toHaveBeenCalledWith('/blocks', { params: undefined })
      expect(result).toEqual(items)
    })

    it('returns [] when data is missing/empty envelope shape', async () => {
      vi.mocked(api.get).mockResolvedValue({
        data: { success: true, message: 'ok', data: { items: undefined } },
      })
      const result = await blocksService.list()
      expect(result).toEqual([])
    })
  })

  describe('get (GET /blocks/{blockId})', () => {
    it('calls the block-scoped path and unwraps the detail', async () => {
      const detail: BlockDetail = {
        block_id: 'blk-9',
        volunteer_id: 'usr-9',
        status: 'ACTIVE',
        reason: 'Unauthorized venue exit',
        blocked_since: '2026-08-01T00:00:00Z',
        blocked_events_remaining: 1,
      }
      vi.mocked(api.get).mockResolvedValue({
        data: { success: true, message: 'ok', data: detail },
      })

      const result = await blocksService.get('blk-9')

      expect(api.get).toHaveBeenCalledWith('/blocks/blk-9')
      expect(result).toEqual(detail)
    })
  })

  describe('remove (POST /blocks/{blockId}/remove)', () => {
    it('POSTs { reason } to the block-scoped remove path and returns { success, message }', async () => {
      const response = { success: true, message: 'Volunteer block removed successfully.' }
      vi.mocked(api.post).mockResolvedValue({ data: response })

      const result = await blocksService.remove('blk-1', {
        reason: 'Administrative review completed.',
      })

      expect(api.post).toHaveBeenCalledWith('/blocks/blk-1/remove', {
        reason: 'Administrative review completed.',
      })
      expect(result).toEqual(response)
    })
  })
})
