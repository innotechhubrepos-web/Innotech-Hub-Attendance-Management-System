import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import {
  createMemoryTokenStorage,
  createLocalStorageTokenStorage,
  createCookieTokenStorage,
  createTokenStorage,
} from './token-storage'

describe('createMemoryTokenStorage', () => {
  it('round-trips a token without touching localStorage', () => {
    const setItem = vi.spyOn(Storage.prototype, 'setItem')
    const storage = createMemoryTokenStorage()

    expect(storage.get()).toBeNull()
    storage.set('tok-123')
    expect(storage.get()).toBe('tok-123')
    storage.clear()
    expect(storage.get()).toBeNull()

    expect(setItem).not.toHaveBeenCalled()
    setItem.mockRestore()
  })

  it('isolates instances from each other', () => {
    const a = createMemoryTokenStorage()
    const b = createMemoryTokenStorage()
    a.set('only-a')
    expect(b.get()).toBeNull()
  })

  it('reports itself as readable', () => {
    expect(createMemoryTokenStorage().isReadable).toBe(true)
  })
})

describe('createLocalStorageTokenStorage', () => {
  beforeEach(() => localStorage.clear())
  afterEach(() => vi.restoreAllMocks())

  it('persists through localStorage', () => {
    const storage = createLocalStorageTokenStorage('test.key')
    storage.set('tok-abc')
    expect(localStorage.getItem('test.key')).toBe('tok-abc')
    expect(storage.get()).toBe('tok-abc')
    storage.clear()
    expect(localStorage.getItem('test.key')).toBeNull()
  })

  it('returns null instead of throwing when storage is unavailable', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('SecurityError: storage disabled')
    })
    const storage = createLocalStorageTokenStorage('test.key')
    expect(() => storage.get()).not.toThrow()
    expect(storage.get()).toBeNull()
  })

  it('swallows write failures rather than crashing auth', () => {
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('QuotaExceededError')
    })
    const storage = createLocalStorageTokenStorage('test.key')
    expect(() => storage.set('tok')).not.toThrow()
  })
})

describe('createCookieTokenStorage', () => {
  it('never exposes the credential to JavaScript', () => {
    const storage = createCookieTokenStorage()
    expect(storage.isReadable).toBe(false)
    // Even after a set() call the token stays invisible: only the server can
    // create a httpOnly cookie, so there is nothing for JS to read back.
    storage.set('should-be-ignored')
    expect(storage.get()).toBeNull()
  })

  it('does not write a document.cookie entry', () => {
    const before = document.cookie
    const storage = createCookieTokenStorage()
    storage.set('tok')
    storage.clear()
    expect(document.cookie).toBe(before)
  })
})

describe('createTokenStorage', () => {
  it.each(['memory', 'localStorage', 'cookie'] as const)('builds the %s strategy', (name) => {
    expect(createTokenStorage(name).name).toBe(name)
  })

  it('throws on an unknown strategy rather than silently downgrading', () => {
    // @ts-expect-error deliberately invalid input
    expect(() => createTokenStorage('sticky-note')).toThrow(/Unknown token storage strategy/)
  })
})
