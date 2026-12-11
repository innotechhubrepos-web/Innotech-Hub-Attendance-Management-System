import { Link } from 'react-router-dom'
import { AlertCircle, ArrowRight, ClipboardCheck, Inbox } from 'lucide-react'
import { useTickets, useApproveTicket, useRejectTicket } from '@/hooks/use-tickets'
import { useSubmissionsForReview } from '@/hooks/use-activity-management'
import { useToast } from '@/components/ui/toast'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatActivityDateTime } from '@/lib/activity-utils'
import { isApiError } from '@/lib/api'
import type { EmergencyTicket } from '@/types/ticket'

/**
 * The administrator's action queue on the dashboard.
 *
 * Two kinds of pending work: emergency-leave requests (approved/rejected inline
 * here, since the tickets pages are event-scoped and there is no cross-event
 * queue) and activity submissions awaiting review (counted, with a link to the
 * review queue where the actual review happens).
 *
 * Approving or rejecting invalidates the tickets query, so the list refreshes
 * to reflect the decision without a manual reload.
 */
const MAX_TICKETS_SHOWN = 4

export function PendingActionsPanel() {
  const { toast } = useToast()

  const ticketsQuery = useTickets({ status: 'PENDING' })
  const submissionsQuery = useSubmissionsForReview()

  const approve = useApproveTicket()
  const reject = useRejectTicket()

  const pendingTickets = ticketsQuery.data ?? []
  const submissionsPending = submissionsQuery.data?.items.length ?? 0
  const actingId = approve.isPending
    ? approve.variables
    : reject.isPending
      ? reject.variables
      : null

  function decide(action: 'approve' | 'reject', ticket: EmergencyTicket) {
    const mutation = action === 'approve' ? approve : reject
    mutation.mutate(ticket.id, {
      onSuccess: () =>
        toast({
          title: action === 'approve' ? 'Request approved.' : 'Request rejected.',
          variant: 'success',
        }),
      onError: (error) =>
        toast({
          title: 'Action failed.',
          description: isApiError(error) ? error.message : 'Please try again.',
          variant: 'destructive',
        }),
    })
  }

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0">
        <CardTitle className="flex items-center gap-2 text-base">
          <ClipboardCheck className="h-5 w-5" aria-hidden="true" />
          Pending actions
        </CardTitle>
        {submissionsPending > 0 && (
          <Link
            to="/admin/review-queue"
            className="inline-flex items-center text-sm font-medium text-primary hover:underline"
          >
            {submissionsPending} to review
            <ArrowRight className="ml-1 h-4 w-4" aria-hidden="true" />
          </Link>
        )}
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Submissions summary — reviewed on the dedicated queue, counted here. */}
        <Link
          to="/admin/review-queue"
          className="flex items-center justify-between rounded-lg border p-3 text-sm transition-colors hover:bg-muted/50"
        >
          <span className="flex items-center gap-2">
            <Inbox className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
            Activity submissions awaiting review
          </span>
          <Badge variant={submissionsPending > 0 ? 'default' : 'secondary'}>
            {submissionsQuery.isPending ? '…' : submissionsPending}
          </Badge>
        </Link>

        {/* Emergency leave requests — actioned inline. */}
        <div className="space-y-2">
          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
            Emergency leave requests
          </p>

          {ticketsQuery.isPending ? (
            <div className="space-y-2">
              {Array.from({ length: 2 }).map((_, i) => (
                <div key={i} className="h-16 animate-pulse rounded-lg border bg-muted" />
              ))}
            </div>
          ) : ticketsQuery.isError ? (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" aria-hidden="true" />
              <AlertDescription className="flex flex-wrap items-center gap-3">
                <span>Couldn&apos;t load pending requests.</span>
                <Button variant="outline" size="sm" onClick={() => ticketsQuery.refetch()}>
                  Retry
                </Button>
              </AlertDescription>
            </Alert>
          ) : pendingTickets.length === 0 ? (
            <p className="rounded-lg border border-dashed p-4 text-center text-sm text-muted-foreground">
              No emergency requests awaiting review.
            </p>
          ) : (
            <ul className="space-y-2">
              {pendingTickets.slice(0, MAX_TICKETS_SHOWN).map((ticket) => {
                const busy = actingId === ticket.id
                return (
                  <li key={ticket.id} className="rounded-lg border p-3">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="font-medium">
                          {ticket.volunteer_name ?? 'A volunteer'}
                        </p>
                        <p className="text-sm text-muted-foreground">{ticket.reason}</p>
                        {ticket.description && (
                          <p className="mt-0.5 text-xs text-muted-foreground">{ticket.description}</p>
                        )}
                        <p className="mt-1 text-xs text-muted-foreground">
                          {formatActivityDateTime(ticket.created_at)}
                        </p>
                      </div>
                      <div className="flex shrink-0 gap-2">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => decide('approve', ticket)}
                          disabled={busy}
                          loading={busy && approve.isPending}
                        >
                          Approve
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          className="text-destructive hover:bg-destructive/10"
                          onClick={() => decide('reject', ticket)}
                          disabled={busy}
                          loading={busy && reject.isPending}
                        >
                          Reject
                        </Button>
                      </div>
                    </div>
                  </li>
                )
              })}
              {pendingTickets.length > MAX_TICKETS_SHOWN && (
                <li className="pt-1 text-center text-xs text-muted-foreground">
                  +{pendingTickets.length - MAX_TICKETS_SHOWN} more awaiting review
                </li>
              )}
            </ul>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
