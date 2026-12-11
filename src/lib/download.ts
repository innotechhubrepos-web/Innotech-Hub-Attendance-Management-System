/**
 * Trigger a browser download for a Blob returned by the API.
 *
 * Centralised because the object-URL dance is easy to get subtly wrong: the URL
 * must be revoked only after the click has been dispatched, and the temporary
 * anchor must be removed whether or not the click throws. Leaking object URLs
 * pins the whole Blob in memory for the life of the document, which matters
 * here because exports can be multi-megabyte spreadsheets.
 */
export function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.style.display = 'none'
  document.body.appendChild(link)

  try {
    link.click()
  } finally {
    link.remove()
    // Defer revocation: revoking synchronously can cancel the download in
    // some browsers before it has actually started reading the URL.
    setTimeout(() => URL.revokeObjectURL(url), 0)
  }
}

/** `beach-cleanup-attendance-2026-08-02.xlsx` — safe, dated, readable. */
export function buildExportFilename(base: string, extension: string, date = new Date()): string {
  const slug = base
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 60)
  const stamp = date.toISOString().slice(0, 10)
  return `${slug || 'export'}-${stamp}.${extension}`
}
