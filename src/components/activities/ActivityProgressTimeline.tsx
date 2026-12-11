/**
 * Activity Progress Timeline Component — Phase 3: Reusable Components
 * Milestone 14 — Display progress updates in chronological order
 * 
 * Module 4: Updated per API Contract
 * GET /assignments/{assignmentId}/progress returns:
 * { items: [{ progress_id, title, description, created_at }] }
 */

import { Clock, AlertCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import type { Progress } from '@/types/activity'

interface ActivityProgressTimelineProps {
  updates?: Progress[]
  isLoading?: boolean
  error?: Error | null
  onRefresh?: () => void
}

export function ActivityProgressTimeline({
  updates = [],
  isLoading = false,
  error,
  onRefresh,
}: ActivityProgressTimelineProps) {
  // Sort chronologically (newest first)
  const sortedUpdates = [...updates].sort(
    (a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime(),
  )

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Progress Timeline</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="space-y-2 animate-pulse">
                <div className="h-4 w-32 bg-gray-200 rounded" />
                <div className="h-20 bg-gray-100 rounded" />
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    )
  }

  if (error) {
    return (
      <Card className="border-red-200 bg-red-50">
        <CardHeader>
          <CardTitle className="text-lg">Progress Timeline</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-start gap-3">
            <AlertCircle className="h-5 w-5 text-red-600 flex-shrink-0 mt-0.5" />
            <div className="flex-1">
              <p className="text-sm font-medium text-red-900">
                Failed to load progress updates
              </p>
              <p className="text-sm text-red-700">Please try refreshing the page.</p>
            </div>
            {onRefresh && (
              <Button
                onClick={onRefresh}
                variant="outline"
                size="sm"
                className="flex-shrink-0"
              >
                Retry
              </Button>
            )}
          </div>
        </CardContent>
      </Card>
    )
  }

  if (sortedUpdates.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Progress Timeline</CardTitle>
          <CardDescription>
            No progress updates yet. Start working on this activity to add updates.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col items-center justify-center py-8 text-gray-400">
            <Clock className="h-12 w-12" />
            <p className="mt-2 text-sm">No progress updates recorded</p>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Progress Timeline</CardTitle>
        <CardDescription>
          {sortedUpdates.length} update{sortedUpdates.length !== 1 ? 's' : ''}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {sortedUpdates.map((update, index) => (
            <div key={update.progress_id} className="flex gap-4">
              {/* Timeline connector */}
              <div className="flex flex-col items-center">
                <div className="h-3 w-3 rounded-full bg-blue-500" />
                {index !== sortedUpdates.length - 1 && (
                  <div className="h-8 w-px bg-gray-200 mt-1" />
                )}
              </div>

              {/* Update content */}
              <div className="flex-1 pb-4">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-sm font-medium text-gray-900">
                      {update.title}
                    </p>
                    <p className="text-xs text-gray-500 mt-0.5">
                      {new Date(update.created_at).toLocaleString()}
                    </p>
                  </div>
                </div>

                {/* Description */}
                <p className="mt-2 text-sm text-gray-700 whitespace-pre-wrap">
                  {update.description}
                </p>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}
