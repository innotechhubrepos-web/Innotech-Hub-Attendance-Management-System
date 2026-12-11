import { AlertCircle, CheckCircle2, Loader2, RefreshCw, XCircle } from 'lucide-react'
import { useBackendHealth } from '@/hooks/use-backend-health'
import { Button } from '@/components/ui/button'
import { env } from '@/lib/env'
import { cn } from '@/lib/utils'

/**
 * Developer diagnostic for backend connectivity and CORS.
 *
 * Turns the roadmap's "verify backend connectivity / verify CORS" steps into
 * something a developer can run from inside the app rather than a manual
 * checklist item.
 *
 * The production guard lives INSIDE the component rather than at the call site:
 * this panel prints the API origin and session state, so it must not be
 * possible to mount it in production by forgetting a conditional somewhere.
 */
export function BackendStatusPanel({ className }: { className?: string }) {
  if (env.isProd) return null
  return <BackendStatusPanelContent className={className} />
}

function BackendStatusPanelContent({ className }: { className?: string }) {
  const { data, isFetching, refetch } = useBackendHealth()

  const reachable = data?.status === 'reachable'

  return (
    <section
      className={cn('rounded-lg border bg-card p-4 text-card-foreground', className)}
      aria-labelledby="backend-status-heading"
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex min-w-0 items-center gap-2">
          <StatusIcon isFetching={isFetching} reachable={reachable} hasData={Boolean(data)} />
          <h2 id="backend-status-heading" className="text-sm font-medium">
            Backend connectivity
          </h2>
        </div>

        <Button
          variant="outline"
          size="sm"
          onClick={() => refetch()}
          disabled={isFetching}
          aria-label="Re-check backend connectivity"
        >
          <RefreshCw className={cn('mr-2 h-3.5 w-3.5', isFetching && 'animate-spin')} aria-hidden="true" />
          {isFetching ? 'Checking…' : 'Re-check'}
        </Button>
      </div>

      {/* Announce result changes to assistive tech without stealing focus. */}
      <div className="mt-3 space-y-2 text-sm" role="status" aria-live="polite">
        {isFetching && !data ? (
          <p className="text-muted-foreground">Probing the backend…</p>
        ) : !data ? (
          <p className="text-muted-foreground">No result yet.</p>
        ) : (
          <>
            <dl className="grid grid-cols-[auto,1fr] gap-x-3 gap-y-1">
              <dt className="text-muted-foreground">API</dt>
              <dd className="truncate font-mono text-xs">{data.apiBaseUrl}</dd>

              <dt className="text-muted-foreground">Status</dt>
              <dd className={cn('font-medium', reachable ? 'text-success' : 'text-destructive')}>
                {reachable ? 'Reachable' : 'Unreachable'}
                {data.httpStatus > 0 && (
                  <span className="ml-1 font-normal text-muted-foreground">
                    (HTTP {data.httpStatus})
                  </span>
                )}
              </dd>

              <dt className="text-muted-foreground">CORS</dt>
              <dd>
                {reachable ? (
                  'Allowed — the browser could read the response.'
                ) : (
                  <span className="text-muted-foreground">Undetermined</span>
                )}
              </dd>

              <dt className="text-muted-foreground">Session</dt>
              <dd>{data.authenticated ? 'Authenticated' : 'Not signed in'}</dd>

              <dt className="text-muted-foreground">Latency</dt>
              <dd>{data.durationMs} ms</dd>
            </dl>

            <p className="text-xs text-muted-foreground">{data.detail}</p>
          </>
        )}
      </div>
    </section>
  )
}

function StatusIcon({
  isFetching,
  reachable,
  hasData,
}: {
  isFetching: boolean
  reachable: boolean
  hasData: boolean
}) {
  if (isFetching && !hasData) {
    return <Loader2 className="h-4 w-4 shrink-0 animate-spin text-muted-foreground" aria-hidden="true" />
  }
  if (!hasData) {
    return <AlertCircle className="h-4 w-4 shrink-0 text-muted-foreground" aria-hidden="true" />
  }
  return reachable ? (
    <CheckCircle2 className="h-4 w-4 shrink-0 text-success" aria-hidden="true" />
  ) : (
    <XCircle className="h-4 w-4 shrink-0 text-destructive" aria-hidden="true" />
  )
}
