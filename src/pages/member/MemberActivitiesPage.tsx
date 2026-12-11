/**
 * Member Activities Page — Phase 2: Pages & Workflows
 * Milestone 14 — Browse assigned activities with status filtering and pagination
 */

import { useState, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  AlertCircle,
  ChevronRight,
  Flag,
  Clock,
} from 'lucide-react'
import { useMemberActivities } from '@/hooks/use-member-activities'
import {
  getAssignmentStatusLabel,
  getAssignmentStatusColor,
  getPriorityLabel,
  getPriorityColor,
} from '@/lib/activity-utils'
import { PageHeader } from '@/pages/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import type { AssignmentStatus } from '@/types/activity'

export function MemberActivitiesPage() {
  const navigate = useNavigate()
  const [selectedStatus, setSelectedStatus] = useState<AssignmentStatus | 'all'>('all')

  // Fetch member's activities
  const {
    data: activities = [],
    isLoading,
    error,
    refetch,
  } = useMemberActivities()

  // Filter by status if selected
  const filteredActivities = useMemo(() => {
    if (selectedStatus === 'all') return activities
    return activities.filter((a) => a.status === selectedStatus)
  }, [activities, selectedStatus])

  const handleActivityClick = (assignmentId: string) => {
    navigate(`/member/activities/${assignmentId}`)
  }

  const statuses: Array<{ value: AssignmentStatus | 'all'; label: string }> = [
    { value: 'all', label: 'All' },
    { value: 'ASSIGNED', label: 'Assigned' },
    { value: 'IN_PROGRESS', label: 'In Progress' },
    { value: 'UNDER_REVIEW', label: 'Under Review' },
    { value: 'VERIFIED', label: 'Verified' },
    { value: 'NEEDS_CHANGES', label: 'Needs Changes' },
  ]

  return (
    <div className="space-y-6 py-8">
      <PageHeader
        title="My Activities"
        description="Browse your assigned activities and track progress"
      />

      {/* Status Filter */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Filter by Status</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap gap-2">
            {statuses.map((status) => (
              <Button
                key={status.value}
                onClick={() => setSelectedStatus(status.value)}
                variant={selectedStatus === status.value ? 'default' : 'outline'}
                size="sm"
              >
                {status.label}
              </Button>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Loading State */}
      {isLoading && (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <Card key={i} className="animate-pulse">
              <CardContent className="h-32 pt-6" />
            </Card>
          ))}
        </div>
      )}

      {/* Error State */}
      {error && (
        <Card className="border-red-200 bg-red-50">
          <CardContent className="flex items-center gap-3 pt-6">
            <AlertCircle className="h-5 w-5 text-red-600" />
            <div>
              <p className="text-sm font-medium text-red-900">Failed to load activities</p>
              <p className="text-sm text-red-700">Please try refreshing the page.</p>
            </div>
            <Button
              onClick={() => refetch()}
              variant="ghost"
              size="sm"
              className="ml-auto"
            >
              Retry
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Empty State */}
      {!isLoading && !error && filteredActivities.length === 0 && (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <Clock className="h-12 w-12 text-gray-300" />
            <p className="mt-4 text-center text-lg font-medium text-gray-600">
              No activities assigned yet
            </p>
            <p className="text-center text-sm text-gray-500">
              When an admin assigns you an activity, it will appear here.
            </p>
          </CardContent>
        </Card>
      )}

      {/* Activities List */}
      {!isLoading && !error && filteredActivities.length > 0 && (
        <div className="space-y-3">
          {filteredActivities.map((activity) => (
            <Card
              key={activity.assignment_id}
              onClick={() => handleActivityClick(activity.assignment_id)}
              className="cursor-pointer transition-all hover:shadow-md"
            >
              <CardContent className="pt-6">
                <div className="flex items-start justify-between">
                  <div className="flex-1 space-y-2">
                    {/* Title */}
                    <h3 className="font-semibold">{activity.title}</h3>

                    {/* Meta Info */}
                    <div className="flex flex-wrap gap-4 text-sm text-gray-600">
                      {/* Priority */}
                      {activity.priority && (
                        <div className="flex items-center gap-1">
                          <Flag className={`h-4 w-4 ${getPriorityColor(activity.priority)}`} />
                          <span>{getPriorityLabel(activity.priority)}</span>
                        </div>
                      )}
                    </div>

                    {/* Status */}
                    <div className="flex items-center justify-between pt-2">
                      <span
                        className={`inline-block rounded px-2 py-1 text-xs font-medium ${getAssignmentStatusColor(activity.status)}`}
                      >
                        {getAssignmentStatusLabel(activity.status)}
                      </span>
                    </div>
                  </div>

                  {/* Arrow */}
                  <ChevronRight className="h-5 w-5 text-gray-400" />
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

    </div>
  )
}
