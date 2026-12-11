/**
 * Observability registry.
 *
 * Import the singletons (`errorReporter`, `analytics`, `metrics`) anywhere.
 * They start as no-ops that only echo to the local logger in development, so
 * the app is fully instrumented while sending nothing anywhere.
 *
 * To wire a real vendor later, implement the interface and register it once at
 * startup — no call sites change:
 *
 *   configureObservability({ errorReporter: createSentryReporter(dsn) })
 */

import { logger } from '@/lib/logger'
import { env } from '@/lib/env'
import type {
  AnalyticsClient,
  ErrorReporter,
  ErrorSeverity,
  EventContext,
  MetricsClient,
  UserContext,
} from './types'

export type * from './types'

/**
 * Keys that must never leave the device. Redacted before any adapter sees the
 * payload, so a future vendor integration cannot leak them by accident.
 */
const FORBIDDEN_KEYS = /password|token|secret|authorization|credential|api[_-]?key/i

/** Strip obviously-sensitive fields from context before it is dispatched. */
export function redactContext(context?: EventContext): EventContext | undefined {
  if (!context) return undefined
  const safe: EventContext = {}
  for (const [key, value] of Object.entries(context)) {
    safe[key] = FORBIDDEN_KEYS.test(key) ? '[REDACTED]' : value
  }
  return safe
}

/* ── Default no-op adapters ─────────────────────────────────────────────── */

const noopErrorReporter: ErrorReporter = {
  name: 'noop',
  captureException(error, context, severity = 'error') {
    // Still visible locally so developers are not flying blind pre-integration.
    if (env.isDev) logger.error(`[observability:${severity}]`, error, redactContext(context))
  },
  captureMessage(message, context, severity = 'error') {
    if (env.isDev) logger.warn(`[observability:${severity}]`, message, redactContext(context))
  },
  setUser() {},
}

const noopAnalytics: AnalyticsClient = {
  name: 'noop',
  track(event, properties) {
    if (env.isDev) logger.debug('[analytics] track', event, redactContext(properties))
  },
  page(name, properties) {
    if (env.isDev) logger.debug('[analytics] page', name, redactContext(properties))
  },
  identify() {},
}

const noopMetrics: MetricsClient = {
  name: 'noop',
  timing(metric, ms, tags) {
    if (env.isDev) logger.debug('[metrics] timing', metric, ms, redactContext(tags))
  },
  increment(metric, value = 1, tags) {
    if (env.isDev) logger.debug('[metrics] increment', metric, value, redactContext(tags))
  },
}

/* ── Registry ───────────────────────────────────────────────────────────── */

let activeErrorReporter: ErrorReporter = noopErrorReporter
let activeAnalytics: AnalyticsClient = noopAnalytics
let activeMetrics: MetricsClient = noopMetrics

export interface ObservabilityConfig {
  errorReporter?: ErrorReporter
  analytics?: AnalyticsClient
  metrics?: MetricsClient
}

/** Register real adapters. Call once during app startup. */
export function configureObservability(config: ObservabilityConfig): void {
  if (config.errorReporter) activeErrorReporter = config.errorReporter
  if (config.analytics) activeAnalytics = config.analytics
  if (config.metrics) activeMetrics = config.metrics
}

/** Restore the no-op adapters (used by tests). */
export function resetObservability(): void {
  activeErrorReporter = noopErrorReporter
  activeAnalytics = noopAnalytics
  activeMetrics = noopMetrics
}

/**
 * Stable façades. These delegate to whatever adapter is registered, so a call
 * site never needs to know which vendor (if any) is active. Every context
 * object is redacted on the way through.
 */
export const errorReporter: ErrorReporter = {
  get name() {
    return activeErrorReporter.name
  },
  captureException: (error: unknown, context?: EventContext, severity?: ErrorSeverity) =>
    activeErrorReporter.captureException(error, redactContext(context), severity),
  captureMessage: (message: string, context?: EventContext, severity?: ErrorSeverity) =>
    activeErrorReporter.captureMessage(message, redactContext(context), severity),
  setUser: (user: UserContext | null) => activeErrorReporter.setUser(user),
}

export const analytics: AnalyticsClient = {
  get name() {
    return activeAnalytics.name
  },
  track: (event: string, properties?: EventContext) =>
    activeAnalytics.track(event, redactContext(properties)),
  page: (pageName: string, properties?: EventContext) =>
    activeAnalytics.page(pageName, redactContext(properties)),
  identify: (user: UserContext | null) => activeAnalytics.identify(user),
}

export const metrics: MetricsClient = {
  get name() {
    return activeMetrics.name
  },
  timing: (metric: string, milliseconds: number, tags?: EventContext) =>
    activeMetrics.timing(metric, milliseconds, redactContext(tags)),
  increment: (metric: string, value?: number, tags?: EventContext) =>
    activeMetrics.increment(metric, value, redactContext(tags)),
}
