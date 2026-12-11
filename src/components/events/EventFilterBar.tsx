import { Search, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  hasActiveFilters,
  type EventFilterState,
  type EventSortField,
  type SortDirection,
} from '@/lib/event-filters'
import type { EventStatus } from '@/types/event'

const STATUS_OPTIONS: { label: string; value: EventStatus | 'all' }[] = [
  { label: 'All', value: 'all' },
  { label: 'Open', value: 'open' },
  { label: 'Scheduled', value: 'scheduled' },
  { label: 'Closed', value: 'closed' },
]

const SORT_OPTIONS: { label: string; field: EventSortField; direction: SortDirection }[] = [
  { label: 'Newest first', field: 'date', direction: 'desc' },
  { label: 'Oldest first', field: 'date', direction: 'asc' },
  { label: 'Title (A–Z)', field: 'title', direction: 'asc' },
  { label: 'Title (Z–A)', field: 'title', direction: 'desc' },
  { label: 'Status', field: 'status', direction: 'asc' },
]

function sortValue(field: EventSortField, direction: SortDirection): string {
  return `${field}:${direction}`
}

export interface EventFilterBarProps {
  filters: EventFilterState
  onChange: (filters: EventFilterState) => void
  onReset: () => void
  /** Number of results after filtering, for the live summary. */
  resultCount: number
  totalCount: number
  /** Optional trailing slot, e.g. a "Create session" button. */
  actions?: React.ReactNode
}

/**
 * Search / status / date-range / sort controls for an event list.
 *
 * Shared by the admin list and the member view so both offer the same filtering
 * vocabulary. Purely controlled — it owns no state, which keeps the filter
 * value in one place in the parent and makes it trivial to persist later.
 */
export function EventFilterBar({
  filters,
  onChange,
  onReset,
  resultCount,
  totalCount,
  actions,
}: EventFilterBarProps) {
  const isFiltered = hasActiveFilters(filters)

  function update(patch: Partial<EventFilterState>) {
    onChange({ ...filters, ...patch })
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
        <div className="grid flex-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {/* Search */}
          <div className="space-y-1.5 sm:col-span-2 lg:col-span-1">
            <Label htmlFor="event-search">Search</Label>
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground"
                aria-hidden="true"
              />
              <Input
                id="event-search"
                type="search"
                value={filters.search}
                onChange={(e) => update({ search: e.target.value })}
                placeholder="Search by title…"
                className="pl-8"
              />
            </div>
          </div>

          {/* Status */}
          <div className="space-y-1.5">
            <Label htmlFor="event-status">Status</Label>
            <Select
              value={filters.status}
              onValueChange={(value) => update({ status: value as EventStatus | 'all' })}
            >
              <SelectTrigger id="event-status">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {STATUS_OPTIONS.map((option) => (
                  <SelectItem key={option.value} value={option.value}>
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Date range */}
          <div className="space-y-1.5">
            <Label htmlFor="event-date-from">From</Label>
            <Input
              id="event-date-from"
              type="date"
              value={filters.dateFrom}
              max={filters.dateTo || undefined}
              onChange={(e) => update({ dateFrom: e.target.value })}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="event-date-to">To</Label>
            <Input
              id="event-date-to"
              type="date"
              value={filters.dateTo}
              min={filters.dateFrom || undefined}
              onChange={(e) => update({ dateTo: e.target.value })}
            />
          </div>
        </div>

        <div className="flex items-end gap-2">
          {/* Sort */}
          <div className="w-full space-y-1.5 sm:w-48">
            <Label htmlFor="event-sort">Sort</Label>
            <Select
              value={sortValue(filters.sortField, filters.sortDirection)}
              onValueChange={(value) => {
                const [field, direction] = value.split(':')
                update({
                  sortField: field as EventSortField,
                  sortDirection: direction as SortDirection,
                })
              }}
            >
              <SelectTrigger id="event-sort">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {SORT_OPTIONS.map((option) => (
                  <SelectItem
                    key={sortValue(option.field, option.direction)}
                    value={sortValue(option.field, option.direction)}
                  >
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {actions}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        {/* Announced so screen-reader users get feedback when filtering changes
            the result set — the visual count alone is not enough. */}
        <p className="text-sm text-muted-foreground" role="status" aria-live="polite">
          {isFiltered
            ? `Showing ${resultCount} of ${totalCount} sessions`
            : `${totalCount} session${totalCount === 1 ? '' : 's'}`}
        </p>

        {isFiltered && (
          <Button variant="ghost" size="sm" onClick={onReset}>
            <X className="mr-1 h-3.5 w-3.5" aria-hidden="true" />
            Clear filters
          </Button>
        )}
      </div>
    </div>
  )
}
