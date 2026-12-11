/**
 * Activity History List Component
 *
 * Display-only component for showing volunteer activity history audit log.
 * Uses contract-compliant /activity/* endpoints.
 */

import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import type { ActivityHistoryItem } from '@/types/activity'

interface ActivityHistoryListProps {
  activities: ActivityHistoryItem[]
  isLoading?: boolean
  error?: Error | null
}

/**
 * Map activity action to display label
 */
function getActionLabel(action: string): string {
  const labels: Record<string, string> = {
    CHECK_IN: 'Checked In',
    CHECK_OUT: 'Checked Out',
    LEFT: 'Left',
    RETURNED: 'Returned',
    EMERGENCY_TICKET_CREATED: 'Emergency Leave Requested',
    EMERGENCY_TICKET_APPROVED: 'Emergency Leave Approved',
    EMERGENCY_TICKET_REJECTED: 'Emergency Leave Rejected',
    ACTIVITY_ASSIGNED: 'Activity Assigned',
    ACTIVITY_COMPLETED: 'Activity Completed',
    LOCATION_UPDATE: 'Location Updated',
    PRESENCE_UPDATE: 'Presence Updated',
  }
  return labels[action] || action
}

/**
 * Map activity action to badge variant
 */
function getActionVariant(
  action: string,
): 'default' | 'secondary' | 'destructive' | 'outline' {
  if (action.includes('CHECK_IN') || action === 'ACTIVITY_COMPLETED') return 'default'
  if (action.includes('CHECK_OUT')) return 'outline'
  if (action.includes('REJECTED') || action === 'LEFT') return 'destructive'
  return 'secondary'
}

/**
 * Format timestamp for display
 */
function formatActivityTime(isoTime: string): string {
  try {
    const date = new Date(isoTime)
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return isoTime
  }
}

export function ActivityHistoryList({ activities, isLoading, error }: ActivityHistoryListProps) {
  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Activity History</CardTitle>
          <CardDescription>Loading activity history...</CardDescription>
        </CardHeader>
      </Card>
    )
  }

  if (error) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Activity History</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-sm text-red-600">Failed to load activity history</div>
        </CardContent>
      </Card>
    )
  }

  if (!activities || activities.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Activity History</CardTitle>
          <CardDescription>No activity records found</CardDescription>
        </CardHeader>
      </Card>
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Activity History</CardTitle>
        <CardDescription>{activities.length} events recorded</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {activities.map((activity) => (
            <div key={activity.id} className="flex items-start space-x-4 border-l-2 border-gray-200 pl-4 pb-4">
              <div className="flex-1 pt-1">
                <div className="flex items-center gap-2">
                  <Badge variant={getActionVariant(activity.activity_type)}>
                    {getActionLabel(activity.activity_type)}
                  </Badge>
                  <time className="text-xs text-gray-500">
                    {formatActivityTime(activity.created_at)}
                  </time>
                </div>

                {activity.title && (
                  <div className="mt-2 text-sm font-medium text-gray-900">
                    {activity.title}
                  </div>
                )}

                {typeof activity.extra_data?.reason === 'string' && (
                  <div className="mt-1 text-sm text-gray-600">
                    <strong>Reason:</strong> {activity.extra_data.reason}
                  </div>
                )}

                {typeof activity.extra_data?.rejection_reason === 'string' && (
                  <div className="mt-1 text-sm text-gray-600">
                    <strong>Rejection:</strong> {activity.extra_data.rejection_reason}
                  </div>
                )}

                {typeof activity.extra_data?.duration_minutes === 'number' && (
                  <div className="mt-1 text-sm text-gray-600">
                    <strong>Duration:</strong> {activity.extra_data.duration_minutes} minutes
                  </div>
                )}

                {typeof activity.extra_data?.distance_meters === 'number' && (
                  <div className="mt-1 text-sm text-gray-600">
                    <strong>Distance:</strong> {Math.round(activity.extra_data.distance_meters)} meters
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}
