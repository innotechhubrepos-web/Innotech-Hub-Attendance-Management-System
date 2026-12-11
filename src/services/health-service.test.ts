import { describe, it, expect, vi, beforeEach } from 'vitest'
import { checkBackendConnectivity } from './health-service'
import { api } from '@/lib/api'

vi.mock('@/lib/api', async () => {
  const actual = await vi.importActual<typeof import('@/lib/api')>('@/lib/api')
  return {
    ...actual,
    api: { get: vi.fn() },
  }
})

describe('checkBackendConnectivity', () => {
  beforeEach(() => vi.clearAllMocks())

  it('reports reachable + authenticated when the probe succeeds', async () => {
    vi.mocked(api.get).mockResolvedValue({ data: {} })

    const result = await checkBackendConnectivity()

    expect(result.status).toBe('reachable')
    expect(result.authenticated).toBe(true)
    expect(result.httpStatus).toBe(200)
  })

  it('treats a 401 as a SUCCESSFUL connectivity check', async () => {
    // The key insight: an auth rejection still proves the request reached the
    // server and that CORS let the browser read the response.
    vi.mocked(api.get).mockRejectedValue({
      code: 'UNAUTHORIZED',
      message: 'Not authenticated',
      status: 401,
    })

    const result = await checkBackendConnectivity()

    expect(result.status).toBe('reachable')
    expect(result.authenticated).toBe(false)
    expect(result.httpStatus).toBe(401)
    expect(result.detail).toMatch(/CORS is configured/i)
  })

  it('treats a 500 as reachable', async () => {
    vi.mocked(api.get).mockRejectedValue({
      code: 'HTTP_ERROR',
      message: 'Request failed (500).',
      status: 500,
    })

    const result = await checkBackendConnectivity()

    expect(result.status).toBe('reachable')
    expect(result.httpStatus).toBe(500)
  })

  it('reports unreachable and names CORS as a possible cause on status 0', async () => {
    vi.mocked(api.get).mockRejectedValue({
      code: 'NETWORK_ERROR',
      message: 'Unable to reach the server.',
      status: 0,
    })

    const result = await checkBackendConnectivity()

    expect(result.status).toBe('unreachable')
    expect(result.authenticated).toBe(false)
    // Must not claim to know which one it is — the browser hides that from JS.
    expect(result.detail).toMatch(/network failure/i)
    expect(result.detail).toMatch(/CORS/i)
  })

  it('distinguishes a timeout from a generic network failure', async () => {
    vi.mocked(api.get).mockRejectedValue({
      code: 'TIMEOUT',
      message: 'The server took too long to respond.',
      status: 0,
    })

    const result = await checkBackendConnectivity()

    expect(result.status).toBe('unreachable')
    expect(result.detail).toMatch(/timeout/i)
  })

  it('never throws, even on an unexpected error shape', async () => {
    vi.mocked(api.get).mockRejectedValue(new Error('boom'))

    await expect(checkBackendConnectivity()).resolves.toMatchObject({
      status: 'unreachable',
    })
  })

  it('disables retry so the result reflects a single attempt', async () => {
    vi.mocked(api.get).mockResolvedValue({ data: {} })

    await checkBackendConnectivity()

    expect(api.get).toHaveBeenCalledWith('/me', { retry: false })
  })

  it('reports the probed origin and a latency measurement', async () => {
    vi.mocked(api.get).mockResolvedValue({ data: {} })

    const result = await checkBackendConnectivity()

    expect(result.apiBaseUrl).toBe('http://localhost:8000')
    expect(result.durationMs).toBeGreaterThanOrEqual(0)
  })
})
