import { Link, useParams } from 'react-router-dom'
import { AlertCircle, ArrowLeft, Check, X } from 'lucide-react'
import { useApproveTicket, useRejectTicket, useTickets } from '@/hooks/use-tickets'
import { PageHeader } from '@/pages/PageHeader'
import { FullPageSpinner } from '@/components/common/FullPageSpinner'
import { Card, CardContent } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  formatTicketTime,
  getTicketStatusColor,
  getTicketStatusLabel,
  isTicketPending,
} from '@/lib/ticket-utils'

/**
 * Administrator emergency-ticket review — per API_contract.md → Emergency Tickets.
 * Lists tickets (GET /tickets?event_id=…) and approves/rejects pending ones.
 */
export function AdminTicketsPage() {
  const { eventId } = useParams<{ eventId: string }>()
  const ticketsQuery = useTickets(eventId ? { event_id: eventId } : undefined)
  const approve = useApproveTicket()
  const reject = useRejectTicket()

  const tickets = ticketsQuery.data ?? []
  const busy = approve.isPending || reject.isPending

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between border-b pb-4">
        <Link
          to={eventId ? `/admin/events/${eventId}` : '/admin/events'}
          className="inline-flex items-center text-sm font-medium text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="mr-1 h-4 w-4" aria-hidden="true" />
          Back to session
        </Link>
      </div>

      <PageHeader
        title="Emergency requests"
        description="Review and act on volunteer emergency leave requests."
      />

      {(approve.isError || reject.isError) && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription>Action failed. Please try again.</AlertDescription>
        </Alert>
      )}

      {ticketsQuery.isLoading ? (
        <FullPageSpinner label="Loading requests…" />
      ) : ticketsQuery.isError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription>Failed to load requests. Please try again.</AlertDescription>
        </Alert>
      ) : tickets.length === 0 ? (
        <div className="rounded-lg border border-dashed p-12 text-center">
          <p className="text-sm text-muted-foreground">No emergency requests for this session.</p>
        </div>
      ) : (
        <ul className="space-y-3">
          {tickets.map((t) => (
            <li key={t.id}>
              <Card>
                <CardContent className="flex flex-col gap-3 py-4 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="font-medium">{t.volunteer_name ?? t.user_id ?? 'Volunteer'}</p>
                      <Badge className={getTicketStatusColor(t.status)}>
                        {getTicketStatusLabel(t.status)}
                      </Badge>
                    </div>
                    <p className="mt-1 text-sm font-medium">{t.reason}</p>
                    {t.description && <p className="text-sm text-muted-foreground">{t.description}</p>}
                    <p className="mt-1 text-xs text-muted-foreground">{formatTicketTime(t.created_at)}</p>
                  </div>
                  {isTicketPending(t.status) && (
                    <div className="flex shrink-0 gap-2">
                      <Button size="sm" onClick={() => approve.mutate(t.id)} disabled={busy}>
                        <Check className="mr-1 h-4 w-4" aria-hidden="true" />
                        Approve
                      </Button>
                      <Button size="sm" variant="outline" onClick={() => reject.mutate(t.id)} disabled={busy}>
                        <X className="mr-1 h-4 w-4" aria-hidden="true" />
                        Reject
                      </Button>
                    </div>
                  )}
                </CardContent>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
