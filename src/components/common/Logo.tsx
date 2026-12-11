import { MapPin } from 'lucide-react'
import { cn } from '@/lib/utils'

/** Application wordmark used in auth screens and the dashboard sidebar. */
export function Logo({ className, compact = false }: { className?: string; compact?: boolean }) {
  return (
    <div className={cn('flex items-center gap-2', className)}>
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
        <MapPin className="h-5 w-5" aria-hidden="true" />
      </span>
      {!compact && (
        <span className="flex flex-col leading-tight">
          <span className="text-sm font-semibold tracking-tight">ITH</span>
          <span className="text-xs text-muted-foreground">Attendance</span>
        </span>
      )}
    </div>
  )
}
