import { describe, it, expect, vi, afterEach } from 'vitest'
import {
  analytics,
  configureObservability,
  errorReporter,
  metrics,
  redactContext,
  resetObservability,
} from './index'
import type { AnalyticsClient, ErrorReporter, MetricsClient } from './types'

function createSpyReporter(): ErrorReporter {
  return {
    name: 'spy',
    captureException: vi.fn(),
    captureMessage: vi.fn(),
    setUser: vi.fn(),
  }
}

describe('redactContext', () => {
  it('redacts credential-bearing keys', () => {
    expect(
      redactContext({
        password: 'hunter2',
        access_token: 'jwt',
        apiKey: 'k',
        authorization: 'Bearer x',
        userId: '42',
      }),
    ).toEqual({
      password: '[REDACTED]',
      access_token: '[REDACTED]',
      apiKey: '[REDACTED]',
      authorization: '[REDACTED]',
      userId: '42',
    })
  })

  it('passes through when there is no context', () => {
    expect(redactContext(undefined)).toBeUndefined()
  })
})

describe('observability registry', () => {
  afterEach(() => {
    resetObservability()
    vi.restoreAllMocks()
  })

  it('defaults to a no-op reporter that sends nothing', () => {
    resetObservability()
    expect(errorReporter.name).toBe('noop')
    // Must not throw with no adapter registered.
    expect(() => errorReporter.captureException(new Error('boom'))).not.toThrow()
  })

  it('dispatches to a registered reporter', () => {
    const spy = createSpyReporter()
    configureObservability({ errorReporter: spy })

    const error = new Error('boom')
    errorReporter.captureException(error, { route: '/admin' }, 'fatal')

    expect(spy.captureException).toHaveBeenCalledWith(error, { route: '/admin' }, 'fatal')
    expect(errorReporter.name).toBe('spy')
  })

  it('redacts secrets before the adapter ever sees them', () => {
    const spy = createSpyReporter()
    configureObservability({ errorReporter: spy })

    errorReporter.captureException(new Error('boom'), { password: 'hunter2', route: '/x' })

    const [, context] = vi.mocked(spy.captureException).mock.calls[0]
    expect(context).toEqual({ password: '[REDACTED]', route: '/x' })
  })

  it('redacts analytics properties too', () => {
    const spy: AnalyticsClient = {
      name: 'spy',
      track: vi.fn(),
      page: vi.fn(),
      identify: vi.fn(),
    }
    configureObservability({ analytics: spy })

    analytics.track('login', { token: 'jwt', method: 'password' })

    expect(spy.track).toHaveBeenCalledWith('login', {
      token: '[REDACTED]',
      method: 'password',
    })
  })

  it('dispatches metrics', () => {
    const spy: MetricsClient = { name: 'spy', timing: vi.fn(), increment: vi.fn() }
    configureObservability({ metrics: spy })

    metrics.timing('api.duration', 120, { endpoint: '/me' })
    metrics.increment('upload.failed')

    expect(spy.timing).toHaveBeenCalledWith('api.duration', 120, { endpoint: '/me' })
    expect(spy.increment).toHaveBeenCalledWith('upload.failed', undefined, undefined)
  })

  it('leaves unconfigured channels as no-ops', () => {
    resetObservability()
    configureObservability({ errorReporter: createSpyReporter() })
    // Only the reporter was replaced.
    expect(analytics.name).toBe('noop')
    expect(metrics.name).toBe('noop')
  })

  it('resetObservability restores defaults', () => {
    configureObservability({ errorReporter: createSpyReporter() })
    expect(errorReporter.name).toBe('spy')
    resetObservability()
    expect(errorReporter.name).toBe('noop')
  })
})
