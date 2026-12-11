/**
 * Token storage strategies.
 *
 * The app must never talk to `localStorage` directly for credentials. All
 * access goes through a `TokenStorageStrategy` so the persistence mechanism is
 * a configuration decision, not something welded into 40 call sites.
 *
 * ─────────────────────────────────────────────────────────────────────────────
 * WHY COOKIE AUTH IS THE RECOMMENDED TARGET
 * ─────────────────────────────────────────────────────────────────────────────
 * A JWT in `localStorage` is readable by any JavaScript running on the origin.
 * One XSS anywhere — in our code or in any dependency — is enough to exfiltrate
 * it, and a stolen bearer token is replayable until it expires. No amount of
 * frontend code fixes this; the token is in a place scripts can read.
 *
 * A `httpOnly; Secure; SameSite=Strict` cookie is NOT readable from JavaScript,
 * so the same XSS cannot steal the credential. The tradeoff is that cookies are
 * attached automatically, which reintroduces CSRF — handled by `SameSite` plus
 * a CSRF token on state-changing requests.
 *
 * Cookie auth requires the BACKEND to set the cookie; a SPA cannot create a
 * httpOnly cookie itself. Until that ships, `memory` is the safest option we
 * can choose unilaterally: the token never touches disk, so it cannot be read
 * from another tab, from a persisted profile, or after the tab closes. Its cost
 * is that a page refresh ends the session unless the backend supports a
 * refresh-token endpoint.
 *
 * See `docs/BACKEND_REQUIREMENTS.md` for the exact server-side contract.
 */

export type TokenStorageStrategyName = 'memory' | 'localStorage' | 'cookie'

export interface TokenStorageStrategy {
  /** Which strategy this is — useful for diagnostics and tests. */
  readonly name: TokenStorageStrategyName
  /**
   * Whether the token value is visible to JavaScript. `false` for cookie auth,
   * where the browser holds the credential and attaches it automatically.
   */
  readonly isReadable: boolean
  /** Current token, or null. Always null for non-readable strategies. */
  get(): string | null
  /** Persist a token. A no-op for cookie auth (the server owns the cookie). */
  set(token: string): void
  /** Drop the local token. For cookie auth the server must expire the cookie. */
  clear(): void
}

/**
 * In-memory token storage (recommended default until cookie auth lands).
 *
 * The token lives only in this module's closure: never written to disk, never
 * visible to another tab, and gone when the tab closes. Session restoration
 * after a refresh requires a backend refresh-token endpoint.
 */
export function createMemoryTokenStorage(): TokenStorageStrategy {
  let token: string | null = null
  return {
    name: 'memory',
    isReadable: true,
    get: () => token,
    set: (value: string) => {
      token = value
    },
    clear: () => {
      token = null
    },
  }
}

const LEGACY_TOKEN_KEY = 'ith.auth.token'

/**
 * localStorage token storage (legacy).
 *
 * Survives reloads, which is why the app shipped with it — but it is readable
 * by any script on the origin. Retained for compatibility and for environments
 * where the backend cannot yet issue cookies. Prefer `memory` or `cookie`.
 *
 * Every access is guarded: Safari private mode, disabled storage, and SSR all
 * throw on `localStorage` access, and auth must not crash the app.
 */
export function createLocalStorageTokenStorage(
  key: string = LEGACY_TOKEN_KEY,
): TokenStorageStrategy {
  return {
    name: 'localStorage',
    isReadable: true,
    get(): string | null {
      try {
        return localStorage.getItem(key)
      } catch {
        return null
      }
    },
    set(token: string): void {
      try {
        localStorage.setItem(key, token)
      } catch {
        /* storage unavailable — session degrades to in-tab only */
      }
    },
    clear(): void {
      try {
        localStorage.removeItem(key)
      } catch {
        /* storage unavailable — nothing to clear */
      }
    },
  }
}

/**
 * Cookie token storage — for a backend that issues a `httpOnly` session cookie.
 *
 * The frontend deliberately cannot read the credential: `get()` returns null
 * and the HTTP client sends `withCredentials: true` so the browser attaches the
 * cookie itself. Nothing here writes a cookie — a JS-written cookie could not
 * be `httpOnly`, which would forfeit the entire benefit.
 *
 * Requires the backend changes documented in docs/BACKEND_REQUIREMENTS.md.
 */
export function createCookieTokenStorage(): TokenStorageStrategy {
  return {
    name: 'cookie',
    isReadable: false,
    // The browser owns the credential; there is nothing for JS to read.
    get: () => null,
    // Intentionally a no-op: only the server may set a httpOnly cookie.
    set: () => {},
    // Intentionally a no-op: only the server may clear a httpOnly cookie
    // (via logout). Clearing local state is handled by AuthContext.
    clear: () => {},
  }
}

export function createTokenStorage(
  strategy: TokenStorageStrategyName,
): TokenStorageStrategy {
  switch (strategy) {
    case 'memory':
      return createMemoryTokenStorage()
    case 'cookie':
      return createCookieTokenStorage()
    case 'localStorage':
      return createLocalStorageTokenStorage()
    default: {
      // Exhaustiveness guard: a new strategy name must be handled explicitly
      // rather than silently falling back to a weaker mechanism.
      const exhaustive: never = strategy
      throw new Error(`Unknown token storage strategy: ${String(exhaustive)}`)
    }
  }
}
