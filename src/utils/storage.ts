/**
 * Auth token access point for the whole app.
 *
 * This module intentionally keeps its original `tokenStorage` shape so every
 * existing import (`api.ts`, `AuthContext.tsx`, tests) keeps working unchanged,
 * but it no longer talks to `localStorage` itself. The actual mechanism is a
 * swappable strategy selected by configuration — see
 * `lib/auth/token-storage.ts` for the strategies and the rationale for
 * preferring httpOnly cookies.
 *
 * Switch mechanisms with VITE_AUTH_TOKEN_STRATEGY = memory | localStorage | cookie
 */

import { env } from '@/lib/env'
import {
  createTokenStorage,
  type TokenStorageStrategy,
  type TokenStorageStrategyName,
} from '@/lib/auth/token-storage'

let activeStrategy: TokenStorageStrategy = createTokenStorage(env.authTokenStrategy)

/**
 * Replace the active strategy at runtime.
 *
 * Intended for tests and for a future migration that swaps to cookie auth
 * without touching call sites. Any token held by the previous strategy is
 * cleared so a credential is never left behind in the old location.
 */
export function setTokenStorageStrategy(strategy: TokenStorageStrategyName): void {
  activeStrategy.clear()
  activeStrategy = createTokenStorage(strategy)
}

/** Which strategy is currently in use (diagnostics/tests). */
export function getTokenStorageStrategyName(): TokenStorageStrategyName {
  return activeStrategy.name
}

/**
 * True when the credential is held somewhere JavaScript can read it.
 * `false` under cookie auth, where the browser attaches it automatically and
 * the HTTP client must send credentials rather than an Authorization header.
 */
export function isTokenReadable(): boolean {
  return activeStrategy.isReadable
}

/**
 * Stable façade used across the app. Delegates to the configured strategy.
 */
export const tokenStorage = {
  get(): string | null {
    return activeStrategy.get()
  },
  set(token: string): void {
    activeStrategy.set(token)
  },
  clear(): void {
    activeStrategy.clear()
  },
}
