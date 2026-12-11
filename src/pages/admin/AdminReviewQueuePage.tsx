/**
 * Admin Review Queue Page — Milestone 16: Phase 3-4
 *
 * Displays all submissions awaiting admin review.
 * Features:
 * - List of pending submissions
 * - Member and activity information
 * - Submission timestamps
 * - Quick actions (View, Review)
 */

import { useNavigate } from 'react-router-dom'
import { AlertCircle, Eye, CheckCircle } from 'lucide-react'
import { useSubmissionsForReview } from '@/hooks/use-activity-management'
import { formatActivityDateTime } from '@/lib/activity-utils'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'

export function AdminReviewQueuePage() {
  const navigate = useNavigate()

  const { data: submissionsData, isLoading, error } = useSubmissionsForReview()

  if (error) {
    return (
      <Alert variant="destructive">
        <AlertCircle className="h-4 w-4" />
        <AlertDescription>
          Failed to load submissions. Please try again.
        </AlertDescription>
      </Alert>
    )
  }

  const submissions = submissionsData?.items || []

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Review Queue</h1>
        <p className="text-gray-600 mt-1">Submissions awaiting your review</p>
      </div>

      {/* Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card>
          <CardContent className="pt-6">
            <div className="text-center">
              <div className="text-2xl font-bold text-gray-900">{submissions.length}</div>
              <p className="text-sm text-gray-600 mt-1">Pending Reviews</p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Submissions List */}
      {isLoading ? (
        <div className="space-y-4">
          {[...Array(3)].map((_, i) => (
            <Card key={i} className="animate-pulse">
              <CardContent className="h-24" />
            </Card>
          ))}
        </div>
      ) : submissions.length === 0 ? (
        <Card>
          <CardContent className="pt-12 pb-12 text-center">
            <CheckCircle className="h-12 w-12 text-green-600 mx-auto mb-4" />
            <p className="text-gray-600 font-medium mb-1">All caught up!</p>
            <p className="text-gray-500 text-sm">
              No submissions awaiting review at this time.
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {submissions.map((submission) => (
            <Card key={submission.assignment_id} className="hover:shadow-md transition-shadow">
              <CardContent className="pt-6">
                <div className="space-y-4">
                  {/* Header with title and priority */}
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1 min-w-0">
                      <h3 className="text-lg font-semibold text-gray-900 break-words">
                        {submission.activity_title || 'Untitled Activity'}
                      </h3>
                      <p className="text-sm text-gray-600 mt-1">
                        Submitted by <span className="font-medium">{submission.member_name}</span>
                      </p>
                    </div>
                    {submission.priority && (
                      <Badge variant="outline" className="capitalize">
                        {submission.priority}
                      </Badge>
                    )}
                  </div>

                  {/* Details */}
                  <div className="text-sm">
                    <p className="text-gray-600 font-medium">Submitted</p>
                    <p className="text-gray-900 mt-1">
                      {formatActivityDateTime(submission.submitted_at)}
                    </p>
                  </div>

                  {/* Action buttons */}
                  <div className="flex gap-2 pt-2 border-t">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() =>
                        navigate(
                          `/admin/submissions/${submission.assignment_id}/review`,
                        )
                      }
                      className="flex-1 gap-2"
                    >
                      <Eye className="h-4 w-4" />
                      View & Review
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
