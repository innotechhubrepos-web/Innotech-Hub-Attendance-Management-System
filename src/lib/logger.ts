/**
 * Central logging utility (Issue #11).
 * 
 * Provides controlled logging that can be:
 * - Gated by environment (stripped in production builds)
 * - Extended to send to external logging services
 * - Filtered by log level
 * - Sanitized to prevent sensitive data leakage
 * 
 * Usage:
 *   import { logger } from '@/lib/logger'
 *   logger.error('Failed to fetch data:', error)
 *   logger.warn('Deprecated API used')
 *   logger.info('User logged in')
 *   logger.debug('Request payload:', data)
 */

type LogLevel = 'debug' | 'info' | 'warn' | 'error'

interface LoggerConfig {
  minLevel: LogLevel
  enabledInProduction: boolean
  sanitize: boolean
}

const LOG_LEVELS: Record<LogLevel, number> = {
  debug: 0,
  info: 1,
  warn: 2,
  error: 3,
}

// Configuration based on environment
const config: LoggerConfig = {
  minLevel: import.meta.env.PROD ? 'warn' : 'debug',
  enabledInProduction: true, // Keep error/warn logging in production
  sanitize: import.meta.env.PROD,
}

/**
 * List of patterns that might contain sensitive data.
 * In production, these fields are redacted from logged objects.
 */
const SENSITIVE_PATTERNS = [
  /password/i,
  /token/i,
  /secret/i,
  /api[_-]?key/i,
  /auth/i,
  /credential/i,
  /bearer/i,
]

/**
 * Sanitize an object by redacting sensitive fields.
 */
function sanitizeValue(value: unknown): unknown {
  if (!config.sanitize) return value

  if (value === null || value === undefined) return value

  if (typeof value === 'string') {
    // Don't log very long strings (potential file contents)
    return value.length > 500 ? `[${value.length} chars]` : value
  }

  if (Array.isArray(value)) {
    return value.map(sanitizeValue)
  }

  if (typeof value === 'object') {
    const sanitized: Record<string, unknown> = {}
    for (const [key, val] of Object.entries(value as Record<string, unknown>)) {
      const isSensitive = SENSITIVE_PATTERNS.some(pattern => pattern.test(key))
      sanitized[key] = isSensitive ? '[REDACTED]' : sanitizeValue(val)
    }
    return sanitized
  }

  return value
}

/**
 * Check if a log level should be logged based on config.
 */
function shouldLog(level: LogLevel): boolean {
  if (import.meta.env.PROD && !config.enabledInProduction) {
    return false
  }
  return LOG_LEVELS[level] >= LOG_LEVELS[config.minLevel]
}

/**
 * Format a log entry with timestamp and level.
 */
function formatMessage(level: LogLevel, ...args: unknown[]): unknown[] {
  const timestamp = new Date().toISOString()
  const prefix = `[${timestamp}] [${level.toUpperCase()}]`
  
  // Sanitize all arguments if in production
  const sanitizedArgs = config.sanitize ? args.map(sanitizeValue) : args
  
  return [prefix, ...sanitizedArgs]
}

/**
 * Central logger instance.
 */
export const logger = {
  /**
   * Log debug information (development only).
   */
  debug(...args: unknown[]): void {
    if (shouldLog('debug')) {
      console.debug(...formatMessage('debug', ...args))
    }
  },

  /**
   * Log informational messages (development only).
   */
  info(...args: unknown[]): void {
    if (shouldLog('info')) {
      console.info(...formatMessage('info', ...args))
    }
  },

  /**
   * Log warning messages (development and production).
   */
  warn(...args: unknown[]): void {
    if (shouldLog('warn')) {
      console.warn(...formatMessage('warn', ...args))
    }
  },

  /**
   * Log error messages (development and production).
   */
  error(...args: unknown[]): void {
    if (shouldLog('error')) {
      console.error(...formatMessage('error', ...args))
    }
  },
}

/**
 * For testing: reset logger config.
 * @internal
 */
export function _resetLoggerConfig() {
  config.minLevel = import.meta.env.PROD ? 'warn' : 'debug'
  config.enabledInProduction = true
  config.sanitize = import.meta.env.PROD
}
