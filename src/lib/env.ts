/**
 * Centralized, validated access to build-time environment configuration.
 *
 * Never read `import.meta.env` directly elsewhere — import from here so every
 * config value has a single, typed, validated source.
 *
 * Design rules (audit: "Production configuration defaults to localhost"):
 *  1. Development/test may fall back to a localhost default for zero-config DX.
 *  2. Production MUST supply an explicit, absolute, non-localhost HTTPS URL.
 *     An invalid production config throws at module load — a build/boot that
 *     fails loudly is strictly safer than a bundle that silently points at
 *     `localhost:8000` and appears to work until it is deployed.
 */

import { z } from 'zod'

/** Runtime modes we distinguish. Vite sets MODE from the build command. */
export type AppMode = 'development' | 'test' | 'production'

const LOCALHOST_HOSTNAMES = new Set(['localhost', '127.0.0.1', '0.0.0.0', '[::1]', '::1'])

const DEV_DEFAULT_API_BASE_URL = 'http://localhost:8000'

/** Strip trailing slashes so callers can always join with a leading-slash path. */
function stripTrailingSlashes(value: string): string {
  return value.replace(/\/+$/, '')
}

export function isLocalhostUrl(value: string): boolean {
  try {
    return LOCALHOST_HOSTNAMES.has(new URL(value).hostname)
  } catch {
    return false
  }
}

/**
 * Base schema shared by every mode: must be a parseable absolute http(s) URL.
 */
const baseUrlSchema = z
  .string()
  .min(1, 'VITE_API_BASE_URL must not be empty.')
  .superRefine((value, ctx) => {
    let url: URL
    try {
      url = new URL(value)
    } catch {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: `VITE_API_BASE_URL must be an absolute URL (received "${value}").`,
      })
      return
    }
    if (url.protocol !== 'http:' && url.protocol !== 'https:') {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: `VITE_API_BASE_URL must use http or https (received "${url.protocol}").`,
      })
    }
  })

/**
 * Production tightens the rules: no localhost, and no plaintext http.
 * Serving the SPA over https while calling a http API is blocked by browsers
 * as mixed content, so this catches a whole class of deploy-day failures.
 */
const productionUrlSchema = baseUrlSchema.superRefine((value, ctx) => {
  let url: URL
  try {
    url = new URL(value)
  } catch {
    return // already reported by baseUrlSchema
  }
  if (LOCALHOST_HOSTNAMES.has(url.hostname)) {
    ctx.addIssue({
      code: z.ZodIssueCode.custom,
      message:
        `VITE_API_BASE_URL points at localhost ("${value}") in a production build. ` +
        'Set it to the deployed backend origin.',
    })
  }
  if (url.protocol !== 'https:') {
    ctx.addIssue({
      code: z.ZodIssueCode.custom,
      message:
        `VITE_API_BASE_URL must use https in production (received "${url.protocol}"). ` +
        'A https page cannot call a http API — the browser blocks it as mixed content.',
    })
  }
})

/**
 * How the auth credential is held. See lib/auth/token-storage.ts for the
 * security tradeoffs; `cookie` is the recommended target once the backend
 * issues httpOnly cookies.
 */
export type TokenStorageStrategyName = 'memory' | 'localStorage' | 'cookie'

const TOKEN_STRATEGIES: readonly TokenStorageStrategyName[] = [
  'memory',
  'localStorage',
  'cookie',
]

/**
 * Default remains `localStorage`: it is what the app already shipped, and
 * changing it silently would log every existing user out on deploy. Switching
 * is a deliberate, configured decision via VITE_AUTH_TOKEN_STRATEGY.
 */
const DEFAULT_TOKEN_STRATEGY: TokenStorageStrategyName = 'localStorage'

/** Request timeout (ms) applied by the shared HTTP client. */
const DEFAULT_API_TIMEOUT_MS = 30_000

export interface AppEnv {
  /** Backend origin without a trailing slash, e.g. https://api.example.org */
  apiBaseUrl: string
  mode: AppMode
  isDev: boolean
  isProd: boolean
  isTest: boolean
  /** Which token storage strategy the auth layer should use. */
  authTokenStrategy: TokenStorageStrategyName
  /** Per-request timeout in milliseconds. */
  apiTimeoutMs: number
}

export interface RawEnv {
  VITE_API_BASE_URL?: string
  VITE_AUTH_TOKEN_STRATEGY?: string
  VITE_API_TIMEOUT_MS?: string
  MODE?: string
  DEV?: boolean
  PROD?: boolean
}

export class EnvValidationError extends Error {
  readonly issues: string[]
  constructor(issues: string[]) {
    super(
      'Invalid environment configuration:\n' +
        issues.map((issue) => `  • ${issue}`).join('\n') +
        '\n\nSee .env.example and docs/DEPLOYMENT.md.',
    )
    this.name = 'EnvValidationError'
    this.issues = issues
  }
}

/**
 * Pure, testable validation. Exported so tests can exercise every mode without
 * mutating the real `import.meta.env`.
 *
 * @throws {EnvValidationError} when the configuration is invalid for the mode.
 */
export function validateEnv(raw: RawEnv): AppEnv {
  const mode: AppMode =
    raw.MODE === 'production' ? 'production' : raw.MODE === 'test' ? 'test' : 'development'

  const isProd = mode === 'production'
  const isTest = mode === 'test'

  // Production must be explicit; other modes may use the localhost default.
  const rawUrl = raw.VITE_API_BASE_URL?.trim()

  if (isProd && !rawUrl) {
    throw new EnvValidationError([
      'VITE_API_BASE_URL is required for production builds but was not set. ' +
        'A production bundle must never silently fall back to localhost.',
    ])
  }

  const candidate = rawUrl || DEV_DEFAULT_API_BASE_URL
  const schema = isProd ? productionUrlSchema : baseUrlSchema
  const parsed = schema.safeParse(candidate)

  if (!parsed.success) {
    throw new EnvValidationError(parsed.error.issues.map((issue) => issue.message))
  }

  // ── Auth token strategy ────────────────────────────────────────────────
  const rawStrategy = raw.VITE_AUTH_TOKEN_STRATEGY?.trim()
  if (rawStrategy && !TOKEN_STRATEGIES.includes(rawStrategy as TokenStorageStrategyName)) {
    throw new EnvValidationError([
      `VITE_AUTH_TOKEN_STRATEGY must be one of ${TOKEN_STRATEGIES.join(' | ')} ` +
        `(received "${rawStrategy}").`,
    ])
  }
  const authTokenStrategy =
    (rawStrategy as TokenStorageStrategyName | undefined) ?? DEFAULT_TOKEN_STRATEGY

  // ── Request timeout ────────────────────────────────────────────────────
  const rawTimeout = raw.VITE_API_TIMEOUT_MS?.trim()
  let apiTimeoutMs = DEFAULT_API_TIMEOUT_MS
  if (rawTimeout) {
    const numeric = Number(rawTimeout)
    if (!Number.isFinite(numeric) || numeric <= 0) {
      throw new EnvValidationError([
        `VITE_API_TIMEOUT_MS must be a positive number of milliseconds (received "${rawTimeout}").`,
      ])
    }
    apiTimeoutMs = numeric
  }

  return {
    apiBaseUrl: stripTrailingSlashes(parsed.data),
    mode,
    isDev: mode === 'development',
    isProd,
    isTest,
    authTokenStrategy,
    apiTimeoutMs,
  }
}

/**
 * The validated environment for the running app.
 *
 * Evaluated once at module load. In production an invalid config throws here,
 * which surfaces immediately at boot rather than as confusing network errors.
 */
export const env: AppEnv = validateEnv({
  VITE_API_BASE_URL: import.meta.env.VITE_API_BASE_URL,
  VITE_AUTH_TOKEN_STRATEGY: import.meta.env.VITE_AUTH_TOKEN_STRATEGY,
  VITE_API_TIMEOUT_MS: import.meta.env.VITE_API_TIMEOUT_MS,
  MODE: import.meta.env.MODE,
  DEV: import.meta.env.DEV,
  PROD: import.meta.env.PROD,
})
