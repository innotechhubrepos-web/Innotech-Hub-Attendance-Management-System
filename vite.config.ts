import { defineConfig } from 'vitest/config'
// `vitest/config` re-exports defineConfig but not the rest of Vite's API.
import { loadEnv, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'
import { fileURLToPath, URL } from 'node:url'

/**
 * Build the Content-Security-Policy for a given API origin.
 *
 * The policy must allow the app to reach its own backend, and that origin
 * differs per environment. Hardcoding it in index.html guarantees the policy is
 * wrong somewhere — either blocking production XHR or shipping a stale
 * `localhost` entry to production.
 */
export function buildCsp(apiBaseUrl: string, isDev: boolean): string {
  let apiOrigin = ''
  try {
    apiOrigin = new URL(apiBaseUrl).origin
  } catch {
    apiOrigin = ''
  }

  // Vite's dev server needs websockets for HMR.
  const connectSrc = ["'self'", apiOrigin, isDev ? 'ws: wss:' : ''].filter(Boolean).join(' ')

  const directives: Record<string, string> = {
    'default-src': "'self'",
    // 'wasm-unsafe-eval' allows WebAssembly compilation without enabling
    // unrestricted JavaScript eval. Required for MediaPipe Tasks Vision face
    // detection. More secure than 'unsafe-eval' which would allow arbitrary
    // string-to-code compilation.
    'script-src': "'self' 'wasm-unsafe-eval'",
    // Inline styles are required by the runtime style injection Tailwind uses.
    // Style-based exfiltration is far weaker than script execution, so this is
    // a deliberate, bounded relaxation.
    'style-src': "'self' 'unsafe-inline'",
    // blob: is needed for locally-previewed camera captures before upload.
    'img-src': ["'self'", "data:", "blob:", "https:", apiOrigin].filter(Boolean).join(" "),
    'font-src': "'self' data:",
    'connect-src': connectSrc,
    'media-src': ["'self'", "blob:", apiOrigin].filter(Boolean).join(" "),
    'object-src': "'none'",
    'frame-ancestors': "'none'",
    'base-uri': "'self'",
    'form-action': "'self'",
  }

  const policy = Object.entries(directives)
    .map(([key, value]) => `${key} ${value}`)
    .join('; ')

  // Only force HTTPS upgrades in production; dev talks plain http to localhost.
  return isDev ? policy : `${policy}; upgrade-insecure-requests`
}

const LOCALHOST_HOSTNAMES = new Set(['localhost', '127.0.0.1', '0.0.0.0', '[::1]', '::1'])

/**
 * Fail a production build whose API URL is missing, localhost, or plaintext.
 *
 * The runtime guard in src/lib/env.ts already refuses to boot such a bundle,
 * but failing here is strictly better: the problem surfaces on the build
 * machine instead of in the browser after the artifact has been deployed.
 */
export function assertProductionEnv(apiBaseUrl: string | undefined): void {
  const problems: string[] = []
  const value = apiBaseUrl?.trim()

  if (!value) {
    problems.push('VITE_API_BASE_URL is not set.')
  } else {
    let url: URL | undefined
    try {
      url = new URL(value)
    } catch {
      problems.push(`VITE_API_BASE_URL is not an absolute URL (received "${value}").`)
    }
    if (url) {
      if (LOCALHOST_HOSTNAMES.has(url.hostname)) {
        problems.push(`VITE_API_BASE_URL points at localhost ("${value}").`)
      }
      if (url.protocol !== 'https:') {
        problems.push(`VITE_API_BASE_URL must use https (received "${url.protocol}").`)
      }
    }
  }

  if (problems.length > 0) {
    throw new Error(
      'Refusing to create a production build with an invalid API configuration:\n' +
        problems.map((p) => `  • ${p}`).join('\n') +
        '\n\nSet VITE_API_BASE_URL to the deployed backend origin. See docs/DEPLOYMENT.md.',
    )
  }
}

/** Injects the environment-appropriate CSP into index.html at build time. */
function cspPlugin(apiBaseUrl: string, isDev: boolean): Plugin {
  return {
    name: 'inject-csp',
    transformIndexHtml(html) {
      return html.replace(
        '<!--CSP-PLACEHOLDER-->',
        `<meta http-equiv="Content-Security-Policy" content="${buildCsp(apiBaseUrl, isDev)}" />`,
      )
    },
  }
}

// https://vite.dev/config/
export default defineConfig(({ mode, command }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const isDev = mode !== 'production'

  // Gate only real production builds; `vite serve` and test runs stay zero-config.
  if (command === 'build' && mode === 'production') {
    assertProductionEnv(env.VITE_API_BASE_URL)
  }

  const apiBaseUrl = env.VITE_API_BASE_URL || 'http://localhost:8000'

  return {
    plugins: [react(), cspPlugin(apiBaseUrl, isDev)],
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
    server: {
      port: 5173,
      host: true,
    },
    build: {
      // Surface genuinely large chunks rather than silencing the warning.
      chunkSizeWarningLimit: 600,
      rollupOptions: {
        output: {
          // Split rarely-changing vendor code so app deploys don't invalidate it.
          manualChunks: {
            'vendor-react': ['react', 'react-dom', 'react-router-dom'],
            'vendor-query': ['@tanstack/react-query'],
            'vendor-forms': ['react-hook-form', '@hookform/resolvers', 'zod'],
          },
        },
      },
    },
    test: {
      environment: 'jsdom',
      globals: true,
      setupFiles: './src/setupTests.ts',
      css: true,
    },
  }
})
