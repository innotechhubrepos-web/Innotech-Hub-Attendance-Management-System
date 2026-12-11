/**
 * Evidence file validation.
 *
 * Client-side validation exists to give fast, specific feedback — it is NOT a
 * security control. `File.type` is derived by the browser from the file
 * extension, so it is trivially spoofable by renaming. The backend MUST
 * independently verify type, size, and content, and run virus scanning before
 * storing anything. See docs/BACKEND_REQUIREMENTS.md.
 *
 * What this module does that the previous inline checks did not:
 *  • counts a whole BATCH correctly (the old code compared every file in a
 *    multi-select against the same pre-loop count, so one drag-and-drop could
 *    blow straight past the photo cap),
 *  • checks the file EXTENSION as well as the MIME type, so a mismatch between
 *    the two is caught rather than trusted,
 *  • reports every problem with the offending filename instead of one generic
 *    message.
 */

import type { EvidenceFileType, ValidationError } from '@/types/evidence'

export interface EvidenceLimitsConfig {
  maxPhotos: number
  maxVideos: number
  maxVideoDurationSeconds: number
  maxFileSizeBytes: number
}

export const DEFAULT_EVIDENCE_LIMITS: EvidenceLimitsConfig = {
  maxPhotos: 10,
  maxVideos: 2,
  maxVideoDurationSeconds: 60,
  maxFileSizeBytes: 50 * 1024 * 1024, // 50 MB
}

/**
 * Allow-list, not a block-list. A block-list of "dangerous" extensions is
 * always incomplete; enumerating what we accept is bounded and auditable.
 */
export const ALLOWED_IMAGE_MIME_TYPES = [
  'image/jpeg',
  'image/png',
  'image/webp',
  'image/heic',
  'image/heif',
] as const

export const ALLOWED_VIDEO_MIME_TYPES = [
  'video/mp4',
  'video/quicktime',
  'video/webm',
] as const

const ALLOWED_IMAGE_EXTENSIONS = new Set(['jpg', 'jpeg', 'png', 'webp', 'heic', 'heif'])
const ALLOWED_VIDEO_EXTENSIONS = new Set(['mp4', 'mov', 'webm'])

export function getExtension(fileName: string): string {
  const lastDot = fileName.lastIndexOf('.')
  if (lastDot === -1 || lastDot === fileName.length - 1) return ''
  return fileName.slice(lastDot + 1).toLowerCase()
}

/** Classify by MIME type; returns null when it is neither photo nor video. */
export function classifyFile(mimeType: string): EvidenceFileType | null {
  if ((ALLOWED_IMAGE_MIME_TYPES as readonly string[]).includes(mimeType)) return 'photo'
  if ((ALLOWED_VIDEO_MIME_TYPES as readonly string[]).includes(mimeType)) return 'video'
  return null
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

/** A file plus any optional metadata we can only learn asynchronously. */
export interface CandidateFile {
  file: File
  /** Video duration in seconds, once probed. */
  duration?: number
}

export interface BatchValidationResult {
  /** Files that passed every check, in input order. */
  accepted: CandidateFile[]
  /** One entry per rejected file, naming the file and the reason. */
  errors: ValidationError[]
}

export interface ValidateBatchOptions {
  /** Files already staged for upload; counts toward the caps. */
  existing?: readonly CandidateFile[]
  limits?: EvidenceLimitsConfig
}

/**
 * Validate a batch of newly-selected files against the limits AND against each
 * other, accounting for what is already staged.
 */
export function validateEvidenceBatch(
  incoming: readonly CandidateFile[],
  options: ValidateBatchOptions = {},
): BatchValidationResult {
  const limits = options.limits ?? DEFAULT_EVIDENCE_LIMITS
  const existing = options.existing ?? []

  // Running totals start from what is already staged and grow as we accept —
  // this is the fix for the batch-counting bug.
  let photoCount = existing.filter((c) => classifyFile(c.file.type) === 'photo').length
  let videoCount = existing.filter((c) => classifyFile(c.file.type) === 'video').length

  const seenSignatures = new Set(
    existing.map((c) => `${c.file.name}:${c.file.size}`),
  )

  const accepted: CandidateFile[] = []
  const errors: ValidationError[] = []

  for (const candidate of incoming) {
    const { file } = candidate
    const kind = classifyFile(file.type)

    if (!kind) {
      errors.push({
        file_name: file.name,
        reason: `Unsupported file type "${file.type || 'unknown'}". Upload a photo or video.`,
        code: 'INVALID_FORMAT',
      })
      continue
    }

    // Extension must agree with the declared MIME type. Neither is
    // authoritative on its own, but a mismatch is a strong signal of a
    // renamed or malformed file and is cheap to catch here.
    const extension = getExtension(file.name)
    const allowedExtensions =
      kind === 'photo' ? ALLOWED_IMAGE_EXTENSIONS : ALLOWED_VIDEO_EXTENSIONS
    if (!extension || !allowedExtensions.has(extension)) {
      errors.push({
        file_name: file.name,
        reason: `File extension ".${extension || '?'}" does not match its ${kind} content type.`,
        code: 'INVALID_FORMAT',
      })
      continue
    }

    if (file.size === 0) {
      errors.push({
        file_name: file.name,
        reason: 'File is empty.',
        code: 'INVALID_FORMAT',
      })
      continue
    }

    if (file.size > limits.maxFileSizeBytes) {
      errors.push({
        file_name: file.name,
        reason: `File is ${formatBytes(file.size)}; the limit is ${formatBytes(limits.maxFileSizeBytes)}.`,
        code: 'FILE_TOO_LARGE',
      })
      continue
    }

    // Cheap duplicate guard: identical name AND size within one submission is
    // nearly always an accidental double-add.
    const signature = `${file.name}:${file.size}`
    if (seenSignatures.has(signature)) {
      errors.push({
        file_name: file.name,
        reason: 'This file has already been added.',
        code: 'UNKNOWN',
      })
      continue
    }

    if (
      kind === 'video' &&
      candidate.duration !== undefined &&
      candidate.duration > limits.maxVideoDurationSeconds
    ) {
      errors.push({
        file_name: file.name,
        reason: `Video is ${Math.round(candidate.duration)}s; the limit is ${limits.maxVideoDurationSeconds}s.`,
        code: 'VIDEO_TOO_LONG',
      })
      continue
    }

    if (kind === 'photo' && photoCount >= limits.maxPhotos) {
      errors.push({
        file_name: file.name,
        reason: `Maximum of ${limits.maxPhotos} photos reached.`,
        code: 'LIMIT_EXCEEDED',
      })
      continue
    }

    if (kind === 'video' && videoCount >= limits.maxVideos) {
      errors.push({
        file_name: file.name,
        reason: `Maximum of ${limits.maxVideos} videos reached.`,
        code: 'LIMIT_EXCEEDED',
      })
      continue
    }

    if (kind === 'photo') photoCount += 1
    else videoCount += 1

    seenSignatures.add(signature)
    accepted.push(candidate)
  }

  return { accepted, errors }
}

/**
 * Magic-byte sniffing for images and videos.
 *
 * Reads the leading bytes and compares them to known container signatures.
 * Stronger than trusting `File.type`, but still only a client-side hint: an
 * attacker controls the whole file and can prepend valid magic bytes. The
 * server must repeat this check.
 */
const MAGIC_SIGNATURES: Array<{ bytes: number[]; offset: number; kind: EvidenceFileType }> = [
  { bytes: [0xff, 0xd8, 0xff], offset: 0, kind: 'photo' }, // JPEG
  { bytes: [0x89, 0x50, 0x4e, 0x47], offset: 0, kind: 'photo' }, // PNG
  { bytes: [0x52, 0x49, 0x46, 0x46], offset: 0, kind: 'photo' }, // RIFF (WebP)
  { bytes: [0x66, 0x74, 0x79, 0x70], offset: 4, kind: 'video' }, // ISO-BMFF (MP4/MOV)
  { bytes: [0x1a, 0x45, 0xdf, 0xa3], offset: 0, kind: 'video' }, // Matroska/WebM
]

export function matchMagicBytes(header: Uint8Array): EvidenceFileType | null {
  for (const signature of MAGIC_SIGNATURES) {
    const slice = header.slice(signature.offset, signature.offset + signature.bytes.length)
    if (slice.length !== signature.bytes.length) continue
    if (signature.bytes.every((byte, index) => slice[index] === byte)) {
      return signature.kind
    }
  }
  return null
}

const HEADER_BYTES = 16

/**
 * Read the leading bytes of a Blob.
 *
 * Tries the cheapest path first (slice + arrayBuffer), then whole-blob
 * arrayBuffer, then FileReader. The fallbacks are not test scaffolding:
 * `Blob.prototype.arrayBuffer` is absent in older Safari and on sliced blobs in
 * some environments, and a hard failure here would block evidence upload
 * entirely on those browsers.
 */
async function readHeaderBytes(file: Blob, length = HEADER_BYTES): Promise<Uint8Array> {
  const head = typeof file.slice === 'function' ? file.slice(0, length) : file

  if (typeof (head as Blob).arrayBuffer === 'function') {
    return new Uint8Array(await (head as Blob).arrayBuffer())
  }

  if (typeof file.arrayBuffer === 'function') {
    return new Uint8Array(await file.arrayBuffer()).slice(0, length)
  }

  // Last resort for browsers without Blob.arrayBuffer.
  return new Promise<Uint8Array>((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () =>
      resolve(new Uint8Array(reader.result as ArrayBuffer).slice(0, length))
    reader.onerror = () => reject(reader.error ?? new Error('Failed to read file header'))
    reader.readAsArrayBuffer(head)
  })
}

/**
 * Read a file's leading bytes and report the content kind they indicate.
 * Returns null when the signature is unrecognised or unreadable.
 */
export async function sniffFileKind(file: Blob): Promise<EvidenceFileType | null> {
  try {
    return matchMagicBytes(await readHeaderBytes(file))
  } catch {
    // Unreadable header is not proof of anything; defer to the other checks
    // (and ultimately to the server) rather than rejecting a valid upload.
    return null
  }
}
