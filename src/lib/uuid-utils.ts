/**
 * UUID Utilities
 *
 * Generates RFC4122 v4 UUIDs using the browser's crypto API when available,
 * falling back to a lightweight time-based UUID for compatibility.
 *
 * Note: This project uses built-in APIs rather than external uuid package.
 */

/**
 * Generate a UUID v4 string using the browser's crypto API if available,
 * otherwise use a lightweight fallback based on timestamp and random values.
 *
 * @returns UUID string (RFC4122 v4 format)
 */
export function generateUUID(): string {
  // Use crypto.randomUUID() if available (modern browsers, Node.js 15+)
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return crypto.randomUUID()
  }

  // Fallback: Lightweight UUID-like string (not cryptographically secure but sufficient)
  // Format: xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx (simplified)
  const timestamp = Date.now().toString(16)
  const randomStr = Math.random().toString(16).substring(2)
  const random2 = Math.random().toString(16).substring(2)

  return `${timestamp}-${randomStr.padEnd(8, '0')}-4${random2.padEnd(7, '0')}-${Math.random().toString(16).substring(2).padEnd(12, '0')}`
}

/**
 * Generate a short UUID-like identifier (not RFC4122 compliant).
 * Useful for temporary local IDs that don't need full UUID guarantees.
 *
 * @param prefix Optional prefix for the ID
 * @returns Prefixed or unprefixed ID string
 */
export function generateShortId(prefix?: string): string {
  const id = `${Date.now()}-${Math.random().toString(36).substring(2, 11)}`
  return prefix ? `${prefix}-${id}` : id
}
