import { formatMonitoringTime, getTimelineEventIcon, getTimelineEventLabel, getTimelineEventColor } from '@/lib/monitoring-utils'
import type { TimelineEvent } from '@/types/monitoring'

interface PresenceTimelineProps {
  events: TimelineEvent[]
  maxItems?: number
  showLoadMore?: boolean
  onLoadMore?: () => void
  isLoading?: boolean
}

/**
 * Reusable timeline component for displaying presence events chronologically.
 * Groups related events and shows timestamps with backend messages.
 */
export function PresenceTimeline({
  events,
  maxItems = 10,
  showLoadMore = false,
  onLoadMore,
  isLoading = false,
}: PresenceTimelineProps) {
  // Sort events chronologically (newest first)
  const sortedEvents = [...events].sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime())

  // Show max items unless showing all
  const displayedEvents = showLoadMore && sortedEvents.length > maxItems ? sortedEvents.slice(0, maxItems) : sortedEvents

  if (displayedEvents.length === 0) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        <p>No timeline events yet.</p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div className="relative">
        {/* Timeline line */}
        <div className="absolute left-6 top-0 bottom-0 w-0.5 bg-muted" />

        {/* Events */}
        <div className="space-y-4">
          {displayedEvents.map((event) => (
            <div key={event.id} className="relative pl-16">
              {/* Timeline dot */}
              <div className={`absolute left-2 top-1 w-4 h-4 rounded-full bg-white border-2 ${getTimelineEventColor(event.event_type).replace('text-', 'border-')}`} />

              {/* Event card */}
              <div className="p-3 rounded-lg border bg-card hover:bg-muted/50 transition-colors">
                <div className="flex items-start justify-between gap-2 mb-1">
                  <div className="flex items-center gap-2">
                    <span className={`text-lg ${getTimelineEventColor(event.event_type)}`}>
                      {getTimelineEventIcon(event.event_type)}
                    </span>
                    <div>
                      <p className="font-medium text-sm">{getTimelineEventLabel(event.event_type)}</p>
                      {event.user_name && <p className="text-xs text-muted-foreground">{event.user_name}</p>}
                    </div>
                  </div>
                  <p className="text-xs text-muted-foreground whitespace-nowrap">{formatMonitoringTime(event.timestamp)}</p>
                </div>

                {/* Message */}
                <p className="text-sm text-foreground mb-2">{event.message}</p>

                {/* Duration if applicable */}
                {event.duration_seconds && (
                  <div className="text-xs text-muted-foreground">
                    Duration: {Math.floor(event.duration_seconds / 60)}m {event.duration_seconds % 60}s
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Load more button */}
      {showLoadMore && sortedEvents.length > maxItems && (
        <button
          onClick={onLoadMore}
          disabled={isLoading}
          className="w-full py-2 px-4 text-sm text-primary hover:bg-muted rounded-md transition-colors disabled:opacity-50"
        >
          {isLoading ? 'Loading...' : `Show older events (${sortedEvents.length - maxItems} more)`}
        </button>
      )}
    </div>
  )
}
