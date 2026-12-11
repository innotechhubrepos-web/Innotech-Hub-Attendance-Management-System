import { describe, it, expect } from 'vitest'
import {
  validateEvidenceBatch,
  classifyFile,
  getExtension,
  matchMagicBytes,
  sniffFileKind,
  formatBytes,
  DEFAULT_EVIDENCE_LIMITS,
} from './file-validation'

function makeFile(name: string, type: string, size = 1024): File {
  const file = new File(['x'], name, { type })
  // File size is read-only; define it so tests can exercise the size rules.
  Object.defineProperty(file, 'size', { value: size })
  return file
}

const photo = (name = 'a.jpg') => ({ file: makeFile(name, 'image/jpeg') })
const video = (name = 'a.mp4', duration?: number) => ({
  file: makeFile(name, 'video/mp4'),
  duration,
})

describe('getExtension', () => {
  it.each([
    ['photo.jpg', 'jpg'],
    ['photo.JPEG', 'jpeg'],
    ['archive.tar.gz', 'gz'],
    ['noextension', ''],
    ['trailingdot.', ''],
  ])('%s → "%s"', (name, expected) => {
    expect(getExtension(name)).toBe(expected)
  })
})

describe('classifyFile', () => {
  it('classifies allowed types', () => {
    expect(classifyFile('image/jpeg')).toBe('photo')
    expect(classifyFile('video/mp4')).toBe('video')
  })

  it('rejects anything outside the allow-list', () => {
    expect(classifyFile('application/pdf')).toBeNull()
    expect(classifyFile('application/x-msdownload')).toBeNull()
    expect(classifyFile('')).toBeNull()
    // image/gif is deliberately not allowed.
    expect(classifyFile('image/gif')).toBeNull()
  })
})

describe('validateEvidenceBatch', () => {
  it('accepts valid photos and videos', () => {
    const result = validateEvidenceBatch([photo('a.jpg'), video('b.mp4')])
    expect(result.accepted).toHaveLength(2)
    expect(result.errors).toHaveLength(0)
  })

  it('enforces the photo cap ACROSS a single batch', () => {
    // The regression this module exists for: the previous inline check compared
    // every file against one pre-loop count, so a single multi-select could add
    // far more than the cap.
    const batch = Array.from({ length: 15 }, (_, i) => photo(`photo-${i}.jpg`))
    const result = validateEvidenceBatch(batch)

    expect(result.accepted).toHaveLength(DEFAULT_EVIDENCE_LIMITS.maxPhotos)
    expect(result.errors).toHaveLength(15 - DEFAULT_EVIDENCE_LIMITS.maxPhotos)
    expect(result.errors[0].code).toBe('LIMIT_EXCEEDED')
  })

  it('counts already-staged files toward the cap', () => {
    const existing = Array.from({ length: 9 }, (_, i) => photo(`old-${i}.jpg`))
    const result = validateEvidenceBatch([photo('new-1.jpg'), photo('new-2.jpg')], { existing })

    expect(result.accepted).toHaveLength(1)
    expect(result.errors).toHaveLength(1)
    expect(result.errors[0].code).toBe('LIMIT_EXCEEDED')
  })

  it('enforces the video cap', () => {
    const result = validateEvidenceBatch([video('1.mp4'), video('2.mp4'), video('3.mp4')])
    expect(result.accepted).toHaveLength(DEFAULT_EVIDENCE_LIMITS.maxVideos)
    expect(result.errors[0].code).toBe('LIMIT_EXCEEDED')
  })

  it('rejects files over the size limit', () => {
    const huge = { file: makeFile('huge.jpg', 'image/jpeg', 60 * 1024 * 1024) }
    const result = validateEvidenceBatch([huge])
    expect(result.accepted).toHaveLength(0)
    expect(result.errors[0].code).toBe('FILE_TOO_LARGE')
    expect(result.errors[0].reason).toMatch(/60\.0 MB/)
  })

  it('rejects empty files', () => {
    const empty = { file: makeFile('empty.jpg', 'image/jpeg', 0) }
    expect(validateEvidenceBatch([empty]).errors[0].code).toBe('INVALID_FORMAT')
  })

  it('rejects unsupported types', () => {
    const pdf = { file: makeFile('doc.pdf', 'application/pdf') }
    const result = validateEvidenceBatch([pdf])
    expect(result.errors[0].code).toBe('INVALID_FORMAT')
    expect(result.errors[0].file_name).toBe('doc.pdf')
  })

  it('rejects an extension that disagrees with the MIME type', () => {
    // An executable renamed to claim image/jpeg still fails the extension check.
    const spoofed = { file: makeFile('payload.exe', 'image/jpeg') }
    const result = validateEvidenceBatch([spoofed])
    expect(result.accepted).toHaveLength(0)
    expect(result.errors[0].code).toBe('INVALID_FORMAT')
    expect(result.errors[0].reason).toMatch(/extension/i)
  })

  it('rejects a video extension on an image MIME type', () => {
    const mismatched = { file: makeFile('clip.mp4', 'image/jpeg') }
    expect(validateEvidenceBatch([mismatched]).errors[0].code).toBe('INVALID_FORMAT')
  })

  it('rejects videos longer than the duration limit', () => {
    const result = validateEvidenceBatch([video('long.mp4', 120)])
    expect(result.errors[0].code).toBe('VIDEO_TOO_LONG')
    expect(result.errors[0].reason).toMatch(/120s/)
  })

  it('accepts a video at exactly the duration limit', () => {
    expect(validateEvidenceBatch([video('ok.mp4', 60)]).accepted).toHaveLength(1)
  })

  it('deduplicates identical files within a batch', () => {
    const result = validateEvidenceBatch([photo('same.jpg'), photo('same.jpg')])
    expect(result.accepted).toHaveLength(1)
    expect(result.errors[0].reason).toMatch(/already been added/)
  })

  it('reports each failure against its own filename', () => {
    const result = validateEvidenceBatch([
      photo('good.jpg'),
      { file: makeFile('bad.pdf', 'application/pdf') },
    ])
    expect(result.accepted).toHaveLength(1)
    expect(result.errors).toHaveLength(1)
    expect(result.errors[0].file_name).toBe('bad.pdf')
  })

  it('honours custom limits', () => {
    const result = validateEvidenceBatch([photo('1.jpg'), photo('2.jpg')], {
      limits: { ...DEFAULT_EVIDENCE_LIMITS, maxPhotos: 1 },
    })
    expect(result.accepted).toHaveLength(1)
  })
})

describe('magic bytes', () => {
  it('recognises a JPEG header', () => {
    expect(matchMagicBytes(new Uint8Array([0xff, 0xd8, 0xff, 0xe0]))).toBe('photo')
  })

  it('recognises a PNG header', () => {
    expect(matchMagicBytes(new Uint8Array([0x89, 0x50, 0x4e, 0x47]))).toBe('photo')
  })

  it('recognises an MP4 ftyp box at offset 4', () => {
    const mp4 = new Uint8Array([0, 0, 0, 0x20, 0x66, 0x74, 0x79, 0x70, 0x69, 0x73, 0x6f, 0x6d])
    expect(matchMagicBytes(mp4)).toBe('video')
  })

  it('returns null for an unrecognised header', () => {
    expect(matchMagicBytes(new Uint8Array([0x4d, 0x5a, 0x90, 0x00]))).toBeNull() // PE/EXE
  })

  it('returns null for a too-short header', () => {
    expect(matchMagicBytes(new Uint8Array([0xff]))).toBeNull()
  })

  it('sniffs a real Blob', async () => {
    const jpeg = new Blob([new Uint8Array([0xff, 0xd8, 0xff, 0xe0, 0x00, 0x10])])
    expect(await sniffFileKind(jpeg)).toBe('photo')

    const bogus = new Blob([new Uint8Array([0x00, 0x01, 0x02, 0x03])])
    expect(await sniffFileKind(bogus)).toBeNull()
  })
})

describe('formatBytes', () => {
  it.each([
    [500, '500 B'],
    [2048, '2 KB'],
    [5 * 1024 * 1024, '5.0 MB'],
  ])('%i → %s', (bytes, expected) => {
    expect(formatBytes(bytes)).toBe(expected)
  })
})
