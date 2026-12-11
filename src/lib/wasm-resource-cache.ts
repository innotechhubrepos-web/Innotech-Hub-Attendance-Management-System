/**
 * WASM Resource Cache - Pre-load and cache MediaPipe WASM resources for offline use
 * 
 * When the app boots online, this service pre-fetches WASM and model files needed
 * by face detection and stores them in IndexedDB. This allows face detection to work
 * when the browser is offline (after initial load), without requiring a service worker.
 * 
 * Resources cached:
 * - /wasm/vision_wasm_internal.js
 * - /wasm/vision_wasm_internal.wasm
 * - /wasm/vision_wasm_module_internal.js
 * - /wasm/vision_wasm_module_internal.wasm
 * - /wasm/vision_wasm_nosimd_internal.js
 * - /wasm/vision_wasm_nosimd_internal.wasm
 * - /models/face_landmarker.task
 */

const DB_NAME = 'mediapipe-wasm-cache'
const DB_VERSION = 1
const STORE_NAME = 'resources'

/**
 * Flag to track whether the fetch interceptor has been installed.
 * This ensures MediaPipe's FilesetResolver is created only after the interceptor
 * is in place, so MediaPipe uses the intercepted fetch and can access cached resources.
 */
let fetchInterceptorInstalled = false
const WASM_RESOURCES = [
  '/wasm/vision_wasm_internal.js',
  '/wasm/vision_wasm_internal.wasm',
  '/wasm/vision_wasm_module_internal.js',
  '/wasm/vision_wasm_module_internal.wasm',
  '/wasm/vision_wasm_nosimd_internal.js',
  '/wasm/vision_wasm_nosimd_internal.wasm',
  '/models/face_landmarker.task',
]

interface CachedResource {
  url: string
  data: ArrayBuffer
  timestamp: number
  mimeType: string
}

let dbInstance: IDBDatabase | null = null
let initPromise: Promise<IDBDatabase> | null = null

/**
 * Initialize IndexedDB for WASM caching
 */
function initializeDatabase(): Promise<IDBDatabase> {
  if (dbInstance) return Promise.resolve(dbInstance)
  if (initPromise) return initPromise

  initPromise = new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, DB_VERSION)

    request.onerror = () => {
      reject(new Error(`Failed to open IndexedDB: ${request.error}`))
    }

    request.onsuccess = () => {
      dbInstance = request.result
      resolve(dbInstance)
    }

    request.onupgradeneeded = (event) => {
      const db = (event.target as IDBOpenDBRequest).result
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: 'url' })
      }
    }
  })

  return initPromise
}

/**
 * Get a resource from cache
 */
async function getCachedResource(url: string): Promise<ArrayBuffer | null> {
  try {
    const db = await initializeDatabase()
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly')
      const store = tx.objectStore(STORE_NAME)
      const request = store.get(url)

      request.onerror = () => {
        reject(new Error(`Failed to read cache: ${request.error}`))
      }

      request.onsuccess = () => {
        const result = request.result as CachedResource | undefined
        resolve(result ? result.data : null)
      }
    })
  } catch (error) {
    console.warn(`[WASM Cache] Failed to get cached resource ${url}:`, error)
    return null
  }
}

/**
 * Store a resource in cache
 */
async function cacheResource(
  url: string,
  data: ArrayBuffer,
  mimeType: string
): Promise<void> {
  try {
    const db = await initializeDatabase()
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite')
      const store = tx.objectStore(STORE_NAME)
      const request = store.put({
        url,
        data,
        timestamp: Date.now(),
        mimeType,
      } as CachedResource)

      request.onerror = () => {
        reject(new Error(`Failed to cache resource: ${request.error}`))
      }

      request.onsuccess = () => {
        resolve()
      }
    })
  } catch (error) {
    console.warn(`[WASM Cache] Failed to cache resource ${url}:`, error)
  }
}

/**
 * Fetch a resource from network or cache
 * When offline, returns cached version if available
 */
async function fetchResource(url: string): Promise<ArrayBuffer> {
  try {
    // Try network first
    const response = await fetch(url)
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`)
    }

    const data = await response.arrayBuffer()
    const mimeType = response.headers.get('content-type') || 'application/octet-stream'

    // Cache for offline use
    await cacheResource(url, data, mimeType)

    return data
  } catch (networkError) {
    // Network failed, try cache
    const cached = await getCachedResource(url)
    if (cached) {
      console.info(`[WASM Cache] Using cached resource: ${url}`)
      return cached
    }

    throw new Error(
      `Failed to fetch ${url} and no cached version available: ${
        networkError instanceof Error ? networkError.message : String(networkError)
      }`
    )
  }
}

/**
 * Pre-load all WASM resources when app boots
 * Returns immediately; loading happens in background
 */
/**
 * Check if the fetch interceptor has been installed.
 * Used by face detection to ensure MediaPipe FilesetResolver is created only after interceptor is ready.
 */
export function isFetchInterceptorReady(): boolean {
  return fetchInterceptorInstalled
}
export function preloadWasmResources(): Promise<void> {
  // Don't await - let this load in background to avoid blocking app init
  loadWasmResourcesInBackground()
  return Promise.resolve()
}

/**
 * Load WASM resources in the background
 */
async function loadWasmResourcesInBackground(): Promise<void> {
  if (!navigator.onLine) {
    console.info('[WASM Cache] App is offline at startup, skipping pre-load')
    return
  }

  console.info('[WASM Cache] Pre-loading WASM resources...')

  const results = await Promise.allSettled(
    WASM_RESOURCES.map((url) =>
      fetchResource(url)
        .then(() => {
          console.debug(`[WASM Cache] Pre-loaded: ${url}`)
        })
        .catch((error) => {
          console.warn(`[WASM Cache] Failed to pre-load ${url}:`, error)
        })
    )
  )

  const successCount = results.filter((r) => r.status === 'fulfilled').length
  console.info(
    `[WASM Cache] Pre-load complete: ${successCount}/${WASM_RESOURCES.length} resources loaded`
  )
}

/**
 * Hook the fetch API to intercept WASM/model requests
 * This allows cached resources to be served when offline.
 * On first load (online), fetch from network and cache in background.
 * On subsequent loads (after cache populated), serve from cache.
 */
export function initializeFetchInterceptor(): void {
  // Mark that the interceptor is now installed
  fetchInterceptorInstalled = true
  const originalFetch = globalThis.fetch

  globalThis.fetch = (async function interceptedFetch(
    input: RequestInfo | URL,
    init?: RequestInit
  ): Promise<Response> {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url

    // Only intercept GET requests for WASM and model resources
    const isWasmOrModel =
      typeof url === 'string' &&
      (url.includes('/wasm/') || url.includes('/models/')) &&
      (!init || !init.method || init.method === 'GET')

    if (!isWasmOrModel) {
      return originalFetch(input, init)
    }

    try {
      // First, try to get from cache (but don't wait if not available)
      let cachedData: ArrayBuffer | null = null
      try {
        cachedData = await Promise.race([
          getCachedResource(url),
          new Promise<null>((resolve) => setTimeout(() => resolve(null), 500)), // 500ms timeout
        ])
      } catch {
        // Ignore cache errors, proceed to network fetch
      }

      if (cachedData) {
        // Determine MIME type
        let contentType = 'application/octet-stream'
        if (url.endsWith('.js')) {
          contentType = 'application/javascript'
        } else if (url.endsWith('.wasm')) {
          contentType = 'application/wasm'
        } else if (url.endsWith('.task')) {
          contentType = 'application/octet-stream'
        }

        return new Response(cachedData, {
          status: 200,
          statusText: 'OK (cached)',
          headers: {
            'Content-Type': contentType,
            'Content-Length': cachedData.byteLength.toString(),
            'X-Cached': 'true',
          },
        })
      }

      // No cached data, fetch from network
      const response = await originalFetch(input, init)
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`)
      }

      const data = await response.arrayBuffer()
      const mimeType = response.headers.get('content-type') || 'application/octet-stream'

      // Cache for offline use (non-blocking)
      cacheResource(url, data, mimeType).catch((err) => {
        console.debug(`[WASM Cache] Failed to cache ${url}:`, err)
      })

      // Return the network response
      return new Response(data, {
        status: 200,
        statusText: 'OK',
        headers: {
          'Content-Type': mimeType,
          'Content-Length': data.byteLength.toString(),
          'X-Cached': 'false',
        },
      })
    } catch (error) {
      // Fall back to original fetch for error handling
      console.debug(`[WASM Cache] Fetch interceptor error, falling back: ${error}`)
      return originalFetch(input, init)
    }
  }) as typeof fetch
}

/**
 * Clear all cached resources
 */
export async function clearWasmCache(): Promise<void> {
  try {
    const db = await initializeDatabase()
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite')
      const store = tx.objectStore(STORE_NAME)
      const request = store.clear()

      request.onerror = () => {
        reject(new Error(`Failed to clear cache: ${request.error}`))
      }

      request.onsuccess = () => {
        console.info('[WASM Cache] Cache cleared')
        resolve()
      }
    })
  } catch (error) {
    console.warn('[WASM Cache] Failed to clear cache:', error)
  }
}

/**
 * Get cache statistics
 */
export async function getWasmCacheStats(): Promise<{
  resourceCount: number
  totalSize: number
  resources: Array<{ url: string; size: number; timestamp: number }>
}> {
  try {
    const db = await initializeDatabase()
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly')
      const store = tx.objectStore(STORE_NAME)
      const request = store.getAll()

      request.onerror = () => {
        reject(new Error(`Failed to get cache stats: ${request.error}`))
      }

      request.onsuccess = () => {
        const resources = request.result as CachedResource[]
        const totalSize = resources.reduce((sum, r) => sum + r.data.byteLength, 0)
        resolve({
          resourceCount: resources.length,
          totalSize,
          resources: resources.map((r) => ({
            url: r.url,
            size: r.data.byteLength,
            timestamp: r.timestamp,
          })),
        })
      }
    })
  } catch (error) {
    console.warn('[WASM Cache] Failed to get cache stats:', error)
    return {
      resourceCount: 0,
      totalSize: 0,
      resources: [],
    }
  }
}





