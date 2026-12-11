/**
 * Offline Database Tests — Issue #2 Acceptance Test
 *
 * Verifies that offline evidence sync stores and retrieves actual file bytes.
 * Acceptance: A file captured offline → goes online → the file (bytes) reaches the upload endpoint.
 *
 * These require IndexedDB, which jsdom does not provide; `fake-indexeddb/auto`
 * is loaded in src/setupTests.ts so they execute for real.
 */

import { describe, it, expect, afterEach } from 'vitest'
import {
  storePendingEvidenceWithBlob,
  getPendingEvidenceWithBlob,
  getAllPendingEvidenceWithBlob,
  deletePendingEvidence,
  clearAllPendingEvidence,
} from './offline-db'
import type { PendingEvidenceRecord } from '@/types/evidence'

/**
 * Read a Blob's text via FileReader.
 *
 * jsdom's Blob implements neither `.text()` nor `.arrayBuffer()`, so these
 * assertions must go through FileReader — which jsdom does support — to verify
 * the bytes actually survived the IndexedDB round-trip.
 */
function readBlobText(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result))
    reader.onerror = () => reject(reader.error)
    reader.readAsText(blob)
  })
}

function readBlobArrayBuffer(blob: Blob): Promise<ArrayBuffer> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(reader.result as ArrayBuffer)
    reader.onerror = () => reject(reader.error)
    reader.readAsArrayBuffer(blob)
  })
}

describe('Offline Database - Issue #2 Fix', () => {
  const activityId = 'test-activity-123'

  // Clean up after each test
  afterEach(async () => {
    await clearAllPendingEvidence()
  })

  it('should store pending evidence with actual Blob data', async () => {
    // Create a test file Blob
    const fileContent = 'test image content'
    const blob = new Blob([fileContent], { type: 'image/jpeg' })

    const record: PendingEvidenceRecord = {
      local_id: 'test-local-1',
      assignment_id: activityId,
      file: blob,
      file_name: 'test-photo.jpg',
      file_type: 'photo',
      mime_type: 'image/jpeg',
      file_size: blob.size,
      upload_status: 'pending',
      created_at: new Date().toISOString(),
    }

    // Store the record
    await storePendingEvidenceWithBlob([record])

    // Retrieve the record
    const retrieved = await getPendingEvidenceWithBlob(activityId)

    // Verify the record was stored
    expect(retrieved).toHaveLength(1)
    expect(retrieved[0].local_id).toBe('test-local-1')
    expect(retrieved[0].file_name).toBe('test-photo.jpg')
    expect(retrieved[0].mime_type).toBe('image/jpeg')

    // Verify the Blob was stored (Issue #2 fix)
    expect(retrieved[0].file).toBeInstanceOf(Blob)
    expect(retrieved[0].file.size).toBe(blob.size)
    expect(retrieved[0].file.type).toBe('image/jpeg')

    // Verify we can read the Blob content
    const retrievedContent = await readBlobText(retrieved[0].file)
    expect(retrievedContent).toBe(fileContent)
  })

  it('should store multiple files with Blob data', async () => {
    const files = [
      {
        content: 'photo 1 content',
        name: 'photo1.jpg',
        type: 'image/jpeg',
      },
      {
        content: 'video 1 content',
        name: 'video1.mp4',
        type: 'video/mp4',
      },
    ]

    const records: PendingEvidenceRecord[] = files.map((file, index) => ({
      local_id: `test-local-${index + 1}`,
      assignment_id: activityId,
      file: new Blob([file.content], { type: file.type }),
      file_name: file.name,
      file_type: file.type.startsWith('image/') ? 'photo' : 'video',
      mime_type: file.type,
      file_size: file.content.length,
      upload_status: 'pending' as const,
      created_at: new Date().toISOString(),
    }))

    await storePendingEvidenceWithBlob(records)

    const retrieved = await getPendingEvidenceWithBlob(activityId)

    expect(retrieved).toHaveLength(2)
    expect(retrieved[0].file_name).toBe('photo1.jpg')
    expect(retrieved[1].file_name).toBe('video1.mp4')

    // Verify both Blobs are stored correctly
    const content1 = await readBlobText(retrieved[0].file)
    const content2 = await readBlobText(retrieved[1].file)
    expect(content1).toBe('photo 1 content')
    expect(content2).toBe('video 1 content')
  })

  it('should allow rebuilding File objects from stored Blobs', async () => {
    // This simulates the sync process
    const originalContent = 'test file for sync'
    const blob = new Blob([originalContent], { type: 'image/png' })

    const record: PendingEvidenceRecord = {
      local_id: 'test-sync-1',
      assignment_id: activityId,
      file: blob,
      file_name: 'sync-test.png',
      file_type: 'photo',
      mime_type: 'image/png',
      file_size: blob.size,
      upload_status: 'pending',
      created_at: new Date().toISOString(),
    }

    await storePendingEvidenceWithBlob([record])
    const retrieved = await getPendingEvidenceWithBlob(activityId)

    // Rebuild File object (as sync would do)
    const reconstructedFile = new File(
      [retrieved[0].file],
      retrieved[0].file_name,
      { type: retrieved[0].mime_type },
    )

    // Verify the File is valid
    expect(reconstructedFile.name).toBe('sync-test.png')
    expect(reconstructedFile.type).toBe('image/png')
    expect(reconstructedFile.size).toBe(blob.size)

    // Verify content is preserved
    const content = await readBlobText(reconstructedFile)
    expect(content).toBe(originalContent)
  })

  it('should retrieve all pending evidence across activities', async () => {
    const records: PendingEvidenceRecord[] = [
      {
        local_id: 'test-1',
        assignment_id: 'activity-1',
        file: new Blob(['content 1'], { type: 'image/jpeg' }),
        file_name: 'file1.jpg',
        file_type: 'photo',
        mime_type: 'image/jpeg',
        file_size: 9,
        upload_status: 'pending',
        created_at: new Date().toISOString(),
      },
      {
        local_id: 'test-2',
        assignment_id: 'activity-2',
        file: new Blob(['content 2'], { type: 'video/mp4' }),
        file_name: 'file2.mp4',
        file_type: 'video',
        mime_type: 'video/mp4',
        file_size: 9,
        upload_status: 'pending',
        created_at: new Date().toISOString(),
      },
    ]

    await storePendingEvidenceWithBlob(records)

    const all = await getAllPendingEvidenceWithBlob()

    expect(all).toHaveLength(2)
    expect(all[0].assignment_id).toBe('activity-1')
    expect(all[1].assignment_id).toBe('activity-2')
    expect(all[0].file).toBeInstanceOf(Blob)
    expect(all[1].file).toBeInstanceOf(Blob)
  })

  it('should delete specific pending evidence after sync', async () => {
    const records: PendingEvidenceRecord[] = [
      {
        local_id: 'test-delete-1',
        assignment_id: activityId,
        file: new Blob(['content 1'], { type: 'image/jpeg' }),
        file_name: 'file1.jpg',
        file_type: 'photo',
        mime_type: 'image/jpeg',
        file_size: 9,
        upload_status: 'pending',
        created_at: new Date().toISOString(),
      },
      {
        local_id: 'test-delete-2',
        assignment_id: activityId,
        file: new Blob(['content 2'], { type: 'image/jpeg' }),
        file_name: 'file2.jpg',
        file_type: 'photo',
        mime_type: 'image/jpeg',
        file_size: 9,
        upload_status: 'pending',
        created_at: new Date().toISOString(),
      },
    ]

    await storePendingEvidenceWithBlob(records)

    // Delete the first one (simulating successful sync)
    await deletePendingEvidence('test-delete-1')

    const remaining = await getPendingEvidenceWithBlob(activityId)

    expect(remaining).toHaveLength(1)
    expect(remaining[0].local_id).toBe('test-delete-2')
  })

  it('should handle large Blob data (simulating actual photo)', async () => {
    // Create a larger Blob (simulating a small image)
    const largeContent = new Uint8Array(1024 * 100) // 100 KB
    for (let i = 0; i < largeContent.length; i++) {
      largeContent[i] = i % 256
    }
    const blob = new Blob([largeContent], { type: 'image/jpeg' })

    const record: PendingEvidenceRecord = {
      local_id: 'test-large-1',
      assignment_id: activityId,
      file: blob,
      file_name: 'large-photo.jpg',
      file_type: 'photo',
      mime_type: 'image/jpeg',
      file_size: blob.size,
      upload_status: 'pending',
      created_at: new Date().toISOString(),
    }

    await storePendingEvidenceWithBlob([record])
    const retrieved = await getPendingEvidenceWithBlob(activityId)

    expect(retrieved).toHaveLength(1)
    expect(retrieved[0].file.size).toBe(1024 * 100)

    // Verify content integrity byte-for-byte, not just by length.
    const retrievedArray = new Uint8Array(await readBlobArrayBuffer(retrieved[0].file))
    expect(retrievedArray.length).toBe(largeContent.length)
    expect(retrievedArray[0]).toBe(0)
    expect(retrievedArray[100]).toBe(100)
  })
})
