/**
 * Observability contracts.
 *
 * The app depends on these interfaces, never on a vendor SDK. Adding Sentry,
 * PostHog, Datadog, or an internal collector later becomes "write an adapter
 * and register it at startup" rather than a change across dozens of files —
 * and the default no-op adapters mean no telemetry leaves the device until
 * someone deliberately opts in.
 */

/** Severity for a reported error. */
export type ErrorSeverity = 'fatal' | 'error' | 'warning'

/** Arbitrary structured context attached to an event. */
export type EventContext = Record<string, unknown>

/**
 * Who the events belong to. Deliberately minimal: an id and a coarse role are
 * enough to debug an issue. Never put names, emails, or tokens here — this
 * object is shipped to a third party.
 */
export interface UserContext {
  id: string
  role?: string
}

/** Reports errors/exceptions to a monitoring backend. */
export interface ErrorReporter {
  readonly name: string
  captureException(error: unknown, context?: EventContext, severity?: ErrorSeverity): void
  captureMessage(message: string, context?: EventContext, severity?: ErrorSeverity): void
  /** Associate subsequent reports with a user; null clears on logout. */
  setUser(user: UserContext | null): void
}

/** Records product analytics events. */
export interface AnalyticsClient {
  readonly name: string
  track(event: string, properties?: EventContext): void
  page(name: string, properties?: EventContext): void
  identify(user: UserContext | null): void
}

/** Records performance metrics. */
export interface MetricsClient {
  readonly name: string
  /** A point-in-time measurement, e.g. request duration in ms. */
  timing(metric: string, milliseconds: number, tags?: EventContext): void
  /** A monotonically increasing count, e.g. upload failures. */
  increment(metric: string, value?: number, tags?: EventContext): void
}
