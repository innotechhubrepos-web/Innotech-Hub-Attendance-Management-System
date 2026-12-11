/* eslint-disable react-refresh/only-export-components */
import * as React from 'react'
import { X } from 'lucide-react'
import { cn } from '@/lib/utils'

/**
 * Minimal dependency-free toast system (no third-party toast library).
 * Provider holds the queue + exposes a stable `toast()`; the viewport renders
 * bottom-right, auto-dismissing after a timeout with a manual close.
 */

type ToastVariant = 'default' | 'success' | 'destructive'

interface ToastOptions {
  title: string
  description?: string
  variant?: ToastVariant
  durationMs?: number
  /**
   * When true the toast does not auto-dismiss and must be closed manually.
   * Use for notifications that require action (a blocked account, a rejected
   * request) where a vanishing toast is the wrong medium.
   */
  persistent?: boolean
  /** Optional click handler (e.g. navigate). Dismisses the toast after firing. */
  onClick?: () => void
}

interface ToastItem extends ToastOptions {
  id: string
}

interface ToastContextValue {
  toast: (opts: ToastOptions) => void
}

const ToastContext = React.createContext<ToastContextValue | null>(null)

export function useToast(): ToastContextValue {
  const ctx = React.useContext(ToastContext)
  if (!ctx) throw new Error('useToast must be used within <ToastProvider>')
  return ctx
}

const VARIANT_CLASS: Record<ToastVariant, string> = {
  default: 'border-border',
  success: 'border-success/50',
  destructive: 'border-destructive/50',
}

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = React.useState<ToastItem[]>([])
  const timers = React.useRef<Record<string, ReturnType<typeof setTimeout>>>({})

  const dismiss = React.useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id))
    const timer = timers.current[id]
    if (timer) {
      clearTimeout(timer)
      delete timers.current[id]
    }
  }, [])

  const toast = React.useCallback(
    (opts: ToastOptions) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
      // Keep at most 4 toasts visible at once.
      setToasts((prev) => [...prev.slice(-3), { ...opts, id }])
      // A persistent toast has no auto-dismiss timer — it stays until the user
      // (or its onClick) closes it.
      if (!opts.persistent) {
        timers.current[id] = setTimeout(() => dismiss(id), opts.durationMs ?? 5000)
      }
    },
    [dismiss],
  )

  React.useEffect(() => {
    const active = timers.current
    return () => Object.values(active).forEach(clearTimeout)
  }, [])

  const value = React.useMemo(() => ({ toast }), [toast])

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="pointer-events-none fixed bottom-0 right-0 z-[100] flex w-full max-w-sm flex-col gap-2 p-4">
        {toasts.map((t) => (
          <div
            key={t.id}
            role="status"
            className={cn(
              'animate-in slide-in-from-bottom-2 fade-in pointer-events-auto flex items-start gap-3 rounded-lg border bg-card p-4 text-card-foreground shadow-lg',
              VARIANT_CLASS[t.variant ?? 'default'],
              t.onClick && 'cursor-pointer transition-shadow hover:shadow-md',
            )}
            onClick={
              t.onClick
                ? () => {
                    t.onClick?.()
                    dismiss(t.id)
                  }
                : undefined
            }
          >
            <div className="min-w-0 flex-1">
              <p className="text-sm font-medium">{t.title}</p>
              {t.description && (
                <p className="mt-1 line-clamp-2 text-sm text-muted-foreground">{t.description}</p>
              )}
            </div>
            <button
              type="button"
              className="shrink-0 rounded-md p-1 text-muted-foreground hover:text-foreground"
              aria-label="Dismiss notification"
              onClick={(e) => {
                e.stopPropagation()
                dismiss(t.id)
              }}
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}
