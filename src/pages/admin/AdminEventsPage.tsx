import { useCallback, useEffect, useMemo, useState } from 'react'
import { Plus, AlertCircle } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useEvents } from '@/hooks/use-events'
import { useCloseEvent } from '@/hooks/use-event-mutation'
import { PageHeader } from '@/pages/PageHeader'
import { EventCard } from '@/components/common/EventCard'
import { EventFilterBar } from '@/components/events/EventFilterBar'
import { Pagination } from '@/components/common/Pagination'
import { Button } from '@/components/ui/button'
import { Alert, AlertDescription } from '@/components/ui/alert'
import {
  applyEventFilters,
  DEFAULT_EVENT_FILTERS,
  DEFAULT_PAGE_SIZE,
  hasActiveFilters,
  type EventFilterState,
} from '@/lib/event-filters'
import type { EventSummary } from '@/types/event'

/**
 * Administrator session list. Lists sessions from GET /sessions and supports
 * viewing detail and closing an open session (the only operations the contract
 * exposes — there is no edit/delete/stats endpoint).
 *
 * Search, date range, sort and pagination run client-side because GET /sessions
 * returns a bare array with no query support. The logic lives in
 * lib/event-filters.ts so it is unit-tested and shared with the member view.
 */
export function AdminEventsPage() {
  const navigate = useNavigate()
  const [filters, setFilters] = useState<EventFilterState>(DEFAULT_EVENT_FILTERS)
  const [page, setPage] = useState(1)

  const eventsQuery = useEvents()
  const closeEventMutation = useCloseEvent()

  const allEvents = useMemo(() => eventsQuery.data ?? [], [eventsQuery.data])

  // Any filter change invalidates the current page number.
  useEffect(() => {
    setPage(1)
  }, [filters])

  const result = useMemo(
    () => applyEventFilters(allEvents, filters, page, DEFAULT_PAGE_SIZE),
    [allEvents, filters, page],
  )

  const handleView = useCallback(
    (event: EventSummary) => navigate(`/admin/events/${event.id}`),
    [navigate],
  )

  const handleClose = useCallback(
    (event: EventSummary) => {
      if (window.confirm(`Close "${event.title}"? Members will no longer be able to check in.`)) {
        closeEventMutation.mutate(event.id)
      }
    },
    [closeEventMutation],
  )

  const isFiltered = hasActiveFilters(filters)

  return (
    <div className="space-y-8">
      <PageHeader title="Sessions" description="Create, view, and close attendance sessions." />

      <EventFilterBar
        filters={filters}
        onChange={setFilters}
        onReset={() => setFilters(DEFAULT_EVENT_FILTERS)}
        resultCount={result.filteredCount}
        totalCount={allEvents.length}
        actions={
          <Button onClick={() => navigate('/admin/events/new')} className="whitespace-nowrap">
            <Plus className="mr-2 h-4 w-4" aria-hidden="true" />
            Create session
          </Button>
        }
      />

      {closeEventMutation.isError && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription>{closeEventMutation.error.message}</AlertDescription>
        </Alert>
      )}

      {/* Exhaustive, mutually exclusive states.
          Branching on `isLoading` instead of `isPending` leaves a hole: a query
          that is pending but not actively fetching (between retries, or paused)
          satisfies none of loading / data / error, and the page renders an
          unexplained blank area. `isPending` covers every unresolved state. */}
      {eventsQuery.isPending ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-48 animate-pulse rounded-lg border bg-muted" />
          ))}
        </div>
      ) : eventsQuery.isError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription className="flex flex-wrap items-center gap-3">
            <span>Failed to load sessions. Please try again.</span>
            <Button variant="outline" size="sm" onClick={() => eventsQuery.refetch()}>
              Retry
            </Button>
          </AlertDescription>
        </Alert>
      ) : (
        <>
          {result.items.length === 0 ? (
            <div className="rounded-lg border border-dashed p-12 text-center">
              {/* Distinguish "nothing exists" from "nothing matches" — the
                  recovery action is different for each. */}
              {allEvents.length === 0 ? (
                <>
                  <p className="text-muted-foreground">
                    No sessions yet. Create your first session to get started.
                  </p>
                  <Button onClick={() => navigate('/admin/events/new')} className="mt-4">
                    <Plus className="mr-2 h-4 w-4" aria-hidden="true" />
                    Create session
                  </Button>
                </>
              ) : (
                <>
                  <p className="text-muted-foreground">No sessions match these filters.</p>
                  {isFiltered && (
                    <Button
                      variant="outline"
                      onClick={() => setFilters(DEFAULT_EVENT_FILTERS)}
                      className="mt-4"
                    >
                      Clear filters
                    </Button>
                  )}
                </>
              )}
            </div>
          ) : (
            <>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {result.items.map((event) => (
                  <EventCard
                    key={event.id}
                    event={event}
                    onView={handleView}
                    onClose={handleClose}
                    showActions
                    isClosing={closeEventMutation.isPending}
                  />
                ))}
              </div>

              <Pagination
                page={result.page}
                totalPages={result.totalPages}
                totalItems={result.totalItems}
                pageSize={result.pageSize}
                hasPrevious={result.hasPrevious}
                hasNext={result.hasNext}
                onPageChange={setPage}
                itemLabel="session"
              />
            </>
          )}
        </>
      )}
    </div>
  )
}
