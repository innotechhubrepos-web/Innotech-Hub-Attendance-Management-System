import { useEffect } from 'react'
import { QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'
import { MotionConfig } from 'framer-motion'
import { queryClient } from '@/lib/query-client'
import { AuthProvider } from '@/contexts/AuthContext'
import { ToastProvider } from '@/components/ui/toast'
import { AppRoutes } from '@/routes/AppRoutes'
import { ErrorBoundary } from '@/components/ErrorBoundary'
import { TRANSITION } from '@/lib/motion'
import { initializeFetchInterceptor, preloadWasmResources } from '@/lib/wasm-resource-cache'

/**
 * Application root: wires the global providers in the order
 * QueryClient → Router → Auth so that auth/session logic can use both
 * server-state caching and navigation.
 *
 * MotionConfig sets the app-wide animation defaults. `reducedMotion="user"`
 * makes every Framer Motion animation honour the OS "reduce motion" setting
 * automatically, so accessibility is the default rather than something each
 * component has to remember.
 *
 * ErrorBoundary wraps AppRoutes so a render error shows a recoverable fallback
 * instead of a blank page.
 * 
 * WASM Resource Cache: Initializes fetch interceptor and pre-loading of MediaPipe WASM
 * and model files for offline use. The fetch interceptor MUST be installed before any
 * code calls MediaPipe's FilesetResolver.forVisionTasks(), because MediaPipe caches a
 * reference to the fetch function at initialization time. If the interceptor is installed
 * after FilesetResolver is called, MediaPipe will use the original fetch and bypass our cache.
 * 
 * Initialization order:
 * 1. initializeFetchInterceptor() - SYNCHRONOUS, installs our fetch wrapper
 * 2. preloadWasmResources() - Starts background preload using intercepted fetch
 * 3. App renders - Components can now safely call MediaPipe's FilesetResolver
 */
function AppWithWasmInit() {
  useEffect(() => {
    // CRITICAL: Install fetch interceptor IMMEDIATELY and SYNCHRONOUSLY
    // This must happen before any code attempts to initialize MediaPipe's FilesetResolver
    initializeFetchInterceptor()
    
    // Start pre-loading WASM resources in background
    // This uses the fetch interceptor we just installed
    preloadWasmResources()
  }, [])

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <MotionConfig reducedMotion="user" transition={TRANSITION.base}>
          <AuthProvider>
            <ToastProvider>
              <ErrorBoundary>
                <AppRoutes />
              </ErrorBoundary>
            </ToastProvider>
          </AuthProvider>
        </MotionConfig>
      </BrowserRouter>
    </QueryClientProvider>
  )
}

export function App() {
  return <AppWithWasmInit />
}
