import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { logger, _resetLoggerConfig } from './logger'

describe('logger', () => {
  let consoleDebugSpy: ReturnType<typeof vi.spyOn>
  let consoleInfoSpy: ReturnType<typeof vi.spyOn>
  let consoleWarnSpy: ReturnType<typeof vi.spyOn>
  let consoleErrorSpy: ReturnType<typeof vi.spyOn>

  beforeEach(() => {
    consoleDebugSpy = vi.spyOn(console, 'debug').mockImplementation(() => {})
    consoleInfoSpy = vi.spyOn(console, 'info').mockImplementation(() => {})
    consoleWarnSpy = vi.spyOn(console, 'warn').mockImplementation(() => {})
    consoleErrorSpy = vi.spyOn(console, 'error').mockImplementation(() => {})
    _resetLoggerConfig()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  describe('log levels', () => {
    it('should log debug messages', () => {
      logger.debug('test message', { data: 'value' })
      expect(consoleDebugSpy).toHaveBeenCalledWith(
        expect.stringMatching(/\[DEBUG\]/),
        'test message',
        { data: 'value' }
      )
    })

    it('should log info messages', () => {
      logger.info('test message')
      expect(consoleInfoSpy).toHaveBeenCalledWith(
        expect.stringMatching(/\[INFO\]/),
        'test message'
      )
    })

    it('should log warn messages', () => {
      logger.warn('test warning')
      expect(consoleWarnSpy).toHaveBeenCalledWith(
        expect.stringMatching(/\[WARN\]/),
        'test warning'
      )
    })

    it('should log error messages', () => {
      logger.error('test error', new Error('failed'))
      expect(consoleErrorSpy).toHaveBeenCalledWith(
        expect.stringMatching(/\[ERROR\]/),
        'test error',
        expect.any(Error)
      )
    })
  })

  describe('timestamp formatting', () => {
    it('should include ISO timestamp in log messages', () => {
      logger.info('test')
      expect(consoleInfoSpy).toHaveBeenCalledWith(
        expect.stringMatching(/\[\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z\]/),
        'test'
      )
    })
  })

  describe('multiple arguments', () => {
    it('should handle multiple arguments', () => {
      logger.error('Failed:', 'reason', { code: 500 }, [1, 2, 3])
      expect(consoleErrorSpy).toHaveBeenCalledWith(
        expect.stringMatching(/\[ERROR\]/),
        'Failed:',
        'reason',
        { code: 500 },
        [1, 2, 3]
      )
    })
  })
})
