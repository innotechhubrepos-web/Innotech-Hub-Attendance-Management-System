import { ChevronLeft, ChevronRight } from 'lucide-react'
import { Button } from '@/components/ui/button'

export interface PaginationProps {
  page: number
  totalPages: number
  totalItems: number
  pageSize: number
  hasPrevious: boolean
  hasNext: boolean
  onPageChange: (page: number) => void
  /** Noun for the summary line, e.g. "session". */
  itemLabel?: string
}

/**
 * Previous/next pagination with a range summary.
 *
 * Renders nothing for a single page — showing disabled controls over a short
 * list is noise. Deliberately not a numbered pager: the lists here are modest
 * and a numbered strip would need its own truncation logic to earn its place.
 */
export function Pagination({
  page,
  totalPages,
  totalItems,
  pageSize,
  hasPrevious,
  hasNext,
  onPageChange,
  itemLabel = 'item',
}: PaginationProps) {
  if (totalPages <= 1) return null

  const firstShown = (page - 1) * pageSize + 1
  const lastShown = Math.min(page * pageSize, totalItems)

  return (
    <nav
      className="flex flex-col items-center justify-between gap-3 border-t pt-4 sm:flex-row"
      aria-label={`${itemLabel} list pagination`}
    >
      <p className="text-sm text-muted-foreground" role="status" aria-live="polite">
        Showing {firstShown}–{lastShown} of {totalItems} {itemLabel}
        {totalItems === 1 ? '' : 's'}
      </p>

      <div className="flex items-center gap-2">
        <Button
          variant="outline"
          size="sm"
          onClick={() => onPageChange(page - 1)}
          disabled={!hasPrevious}
        >
          <ChevronLeft className="mr-1 h-4 w-4" aria-hidden="true" />
          Previous
        </Button>

        <span className="px-2 text-sm text-muted-foreground">
          Page {page} of {totalPages}
        </span>

        <Button variant="outline" size="sm" onClick={() => onPageChange(page + 1)} disabled={!hasNext}>
          Next
          <ChevronRight className="ml-1 h-4 w-4" aria-hidden="true" />
        </Button>
      </div>
    </nav>
  )
}
