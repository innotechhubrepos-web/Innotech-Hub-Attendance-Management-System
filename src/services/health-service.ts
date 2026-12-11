/**
 * Backend connectivity probe (Foundation — "Verify backend connectivity" /
 * "Verify CORS configuration").
 *
 * The API contract defines no dedicated health endpoint, so this probes a real
 * contract endpoint (`GET /me`) instead of inventing one. That is deliberate:
 *
 *   ANY HTTP response — including 401 — proves the backend is reachable AND
 *   that CORS allowed the browser to read the response.
 *
 * Only a status of 0 (no response object at all) indicates a transport-level
 * failure. Crucially, **JavaScript cannot distinguish a CORS rejection from a
 * network failure**: the browser deliberately withholds the response from the
 * page and surfaces the reason only in its own console. So a failed probe is
 * reported as "network or CORS" rather than guessing, with a pointer to where
 * the real answer is.
 */

import { api, isApiError } from '@/lib/api'
import { env } from '@/lib/env'

export type ConnectivityStatus =
  /** Backend responded (any HTTP status). Connectivity and CORS are working. */
  | 'reachable'
  /** No response reached us: server down, wrong URL, DNS, or CORS rejection. */
  | 'unreachable'

export interface ConnectivityResult {
  status: ConnectivityStatus
  /** The origin that was probed. */
  apiBaseUrl: string
  /** HTTP status observed, or 0 when nothing came back. */
  httpStatus: number
  /**
   * True when the backend answered but rejected us as unauthenticated. This is
   * a SUCCESSFUL connectivity check — it is the expected result when probing
   * without a session.
   */
  authenticated: boolean
  /** Human-readable explanation suitable for a developer diagnostic panel. */
  detail: string
  /** Round-trip time in ms. */
  durationMs: number
}

/**
 * Probe the backend once.
 *
 * Never throws — connectivity failure is the thing being measured, not an
 * exceptional condition. Retry is disabled so the result reflects a single
 * attempt rather than the client's retry policy.
 */
export async function checkBackendConnectivity(): Promise<ConnectivityResult> {
  const startedAt = performance.now()
  const apiBaseUrl = env.apiBaseUrl

  const finish = (
    partial: Omit<ConnectivityResult, 'apiBaseUrl' | 'durationMs'>,
  ): ConnectivityResult => ({
    ...partial,
    apiBaseUrl,
    durationMs: Math.round(performance.now() - startedAt),
  })

  try {
    await api.get('/me', { retry: false })
    return finish({
      status: 'reachable',
      httpStatus: 200,
      authenticated: true,
      detail: 'Backend reachable and the current session is valid.',
    })
  } catch (error) {
    if (!isApiError(error)) {
      return finish({
        status: 'unreachable',
        httpStatus: 0,
        authenticated: false,
        detail: 'Unexpected client error while probing the backend.',
      })
    }

    // A response came back — connectivity and CORS are fine regardless of code.
    if (error.status > 0) {
      const authenticated = error.status !== 401
      return finish({
        status: 'reachable',
        httpStatus: error.status,
        authenticated,
        detail:
          error.status === 401
            ? 'Backend reachable and CORS is configured. Not signed in (401), which is the expected response for an unauthenticated probe.'
            : `Backend reachable and CORS is configured (HTTP ${error.status}).`,
      })
    }

    if (error.code === 'TIMEOUT') {
      return finish({
        status: 'unreachable',
        httpStatus: 0,
        authenticated: false,
        detail: `No response within the configured timeout (${env.apiTimeoutMs}ms). The server may be starting up or overloaded.`,
      })
    }

    return finish({
      status: 'unreachable',
      httpStatus: 0,
      authenticated: false,
      detail:
        `No response from ${apiBaseUrl}. This is either a network failure ` +
        '(server down, wrong VITE_API_BASE_URL, DNS) or a CORS rejection — ' +
        'the browser hides which one from JavaScript. Open the browser console ' +
        'and Network tab: a CORS problem is reported there explicitly.',
    })
  }
}
