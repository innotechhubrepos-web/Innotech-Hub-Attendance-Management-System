import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { buildExportFilename, downloadBlob } from './download'

describe('buildExportFilename', () => {
  const date = new Date('2026-08-02T12:00:00Z')

  it('slugifies the base name and appends a dated extension', () => {
    expect(buildExportFilename('Beach Cleanup Drive-attendance', 'xlsx', date)).toBe(
      'beach-cleanup-drive-attendance-2026-08-02.xlsx',
    )
  })

  it('collapses punctuation and strips leading/trailing separators', () => {
    expect(buildExportFilename('  ***Food   Drive!!!  ', 'csv', date)).toBe(
      'food-drive-2026-08-02.csv',
    )
  })

  it('falls back to a generic name when nothing survives slugification', () => {
    expect(buildExportFilename('!!!', 'csv', date)).toBe('export-2026-08-02.csv')
  })

  it('caps an over-long base name', () => {
    const name = buildExportFilename('a'.repeat(200), 'xlsx', date)
    expect(name.length).toBeLessThan(90)
  })
})

describe('downloadBlob', () => {
  let createObjectURL: ReturnType<typeof vi.fn>
  let revokeObjectURL: ReturnType<typeof vi.fn>

  beforeEach(() => {
    vi.useFakeTimers()
    createObjectURL = vi.fn(() => 'blob:mock-url')
    revokeObjectURL = vi.fn()
    // jsdom implements neither of these.
    Object.defineProperty(URL, 'createObjectURL', { value: createObjectURL, writable: true })
    Object.defineProperty(URL, 'revokeObjectURL', { value: revokeObjectURL, writable: true })
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('clicks a temporary anchor carrying the filename', () => {
    const clicked: string[] = []
    const originalCreate = document.createElement.bind(document)
    vi.spyOn(document, 'createElement').mockImplementation((tag: string) => {
      const el = originalCreate(tag)
      if (tag === 'a') {
        el.click = () => clicked.push((el as HTMLAnchorElement).download)
      }
      return el
    })

    downloadBlob(new Blob(['x']), 'report-2026-08-02.xlsx')

    expect(createObjectURL).toHaveBeenCalledOnce()
    expect(clicked).toEqual(['report-2026-08-02.xlsx'])
  })

  it('removes the anchor from the document', () => {
    downloadBlob(new Blob(['x']), 'f.xlsx')
    expect(document.querySelectorAll('a[download]')).toHaveLength(0)
  })

  it('defers revocation rather than revoking synchronously', () => {
    // Revoking before the browser has read the URL cancels the download.
    downloadBlob(new Blob(['x']), 'f.xlsx')
    expect(revokeObjectURL).not.toHaveBeenCalled()

    vi.runAllTimers()
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:mock-url')
  })

  it('still cleans up when the click throws', () => {
    const originalCreate = document.createElement.bind(document)
    vi.spyOn(document, 'createElement').mockImplementation((tag: string) => {
      const el = originalCreate(tag)
      if (tag === 'a') {
        el.click = () => {
          throw new Error('popup blocked')
        }
      }
      return el
    })

    expect(() => downloadBlob(new Blob(['x']), 'f.xlsx')).toThrow('popup blocked')
    // The anchor must not be left behind, and the URL must still be released.
    expect(document.querySelectorAll('a[download]')).toHaveLength(0)
    vi.runAllTimers()
    expect(revokeObjectURL).toHaveBeenCalled()
  })
})
