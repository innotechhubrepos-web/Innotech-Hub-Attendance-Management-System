/**
 * Submission Preparation Component — Milestone 16: Phase 1
 *
 * Displays submission summary before member submits for review.
 * Shows:
 * - Progress summary
 * - Evidence summary
 * - Hours completed
 * - Required submission information
 * - Basic validation
 * - Submission confirmation
 */

import { AlertCircle, CheckCircle, Clock, AlertTriangle, FileText, MessageSquare } from 'lucide-react'
import type { Assignment, Activity } from '@/types/activity'
import type { Evidence } from '@/types/evidence'
import { formatActivityDate, formatHours } from '@/lib/activity-utils'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'

interface SubmissionPreparationProps {
  assignment: Assignment
  activity: Activity
  evidence?: Evidence[]
  isLoading?: boolean
  isSubmitting?: boolean
  onSubmit: (payload: { notes?: string; hours_completed?: number }) => void
  onCancel: () => void
}

export function SubmissionPreparation({
  assignment,
  activity,
  evidence,
  isLoading = false,
  isSubmitting = false,
  onSubmit,
  onCancel,
}: SubmissionPreparationProps) {
  // Normalize evidence to empty array if undefined
  const evidenceList = evidence || []
  
  // Validate submission readiness
  const errors: string[] = []
  if (evidenceList.length === 0) {
    errors.push('At least one evidence file is required')
  }
  // REMOVED: Hours completed validation - hours are not required for submission

  const canSubmit = errors.length === 0

  // Resubmission: the admin previously sent this back with required changes.
  const isResubmission = assignment.status === 'NEEDS_CHANGES'

  const handleSubmit = () => {
    if (canSubmit) {
      onSubmit({
        hours_completed: assignment.hours_completed,
        notes: `Submission for ${activity.title}`,
      })
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold tracking-tight">
          {isResubmission ? 'Review Before Resubmitting' : 'Review Before Submitting'}
        </h2>
        <p className="text-gray-600 mt-1">
          Please review your submission summary before submitting for review
        </p>
      </div>

      {/* Previous administrator remarks (resubmission) */}
      {isResubmission && assignment.admin_remarks && (
        <Card className="border-orange-200 bg-orange-50">
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2 text-orange-900">
              <MessageSquare className="h-4 w-4" />
              Changes Requested by Administrator
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-orange-900 whitespace-pre-wrap">
              {assignment.admin_remarks}
            </p>
            {assignment.revision_required_by && (
              <p className="text-xs text-orange-700 mt-2">
                Resubmit by: {formatActivityDate(assignment.revision_required_by)}
              </p>
            )}
            <p className="text-xs text-orange-700 mt-2">
              Make the requested corrections, then resubmit for review.
            </p>
          </CardContent>
        </Card>
      )}

      {/* Activity Summary */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <FileText className="h-4 w-4" />
            Activity Summary
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <p className="text-sm font-medium text-gray-700 mb-1">Activity</p>
            <p className="text-lg font-semibold">{activity.title}</p>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            <div>
              <p className="text-sm font-medium text-gray-700 mb-1">Category</p>
              <Badge variant="outline" className="capitalize">
                {activity.category?.replace('_', ' ') || 'N/A'}
              </Badge>
            </div>
            <div>
              <p className="text-sm font-medium text-gray-700 mb-1">Priority</p>
              <Badge variant="outline" className="capitalize">
                {activity.priority || 'N/A'}
              </Badge>
            </div>
            {activity.due_date && (
              <div>
                <p className="text-sm font-medium text-gray-700 mb-1">Due Date</p>
                <p className="text-sm font-semibold">{formatActivityDate(activity.due_date)}</p>
              </div>
            )}
          </div>

          {activity.description && (
            <div>
              <p className="text-sm font-medium text-gray-700 mb-1">Description</p>
              <p className="text-sm text-gray-600 whitespace-pre-wrap">{activity.description}</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Progress Summary */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Clock className="h-4 w-4" />
            Progress Summary
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            <div>
              <p className="text-sm font-medium text-gray-700 mb-1">Assigned Date</p>
              <p className="text-sm font-semibold">
                {formatActivityDate(assignment.assigned_date)}
              </p>
            </div>
            <div>
              <p className="text-sm font-medium text-gray-700 mb-1">Start Date</p>
              <p className="text-sm font-semibold">
                {assignment.start_date ? formatActivityDate(assignment.start_date) : 'Not started'}
              </p>
            </div>
            <div>
              <p className="text-sm font-medium text-gray-700 mb-1">Estimated Hours</p>
              <p className="text-sm font-semibold">
                {assignment.hours_estimated ? formatHours(assignment.hours_estimated) : 'N/A'}
              </p>
            </div>
          </div>

          {assignment.hours_completed ? (
            <div className="bg-green-50 border border-green-200 rounded p-3">
              <p className="text-sm font-medium text-green-900 mb-1">Hours Completed</p>
              <p className="text-lg font-bold text-green-700">{formatHours(assignment.hours_completed)}</p>
              {assignment.hours_estimated && (
                <p className="text-xs text-green-700 mt-1">
                  {Math.round((assignment.hours_completed / assignment.hours_estimated) * 100)}% of
                  estimated
                </p>
              )}
            </div>
          ) : (
            <div className="bg-yellow-50 border border-yellow-200 rounded p-3">
              <p className="text-sm font-medium text-yellow-900">Hours not recorded</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Evidence Summary */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <CheckCircle className="h-4 w-4" />
            Evidence Submitted
          </CardTitle>
        </CardHeader>
        <CardContent>
          {evidenceList.length > 0 ? (
            <div className="space-y-3">
              <p className="text-sm font-medium text-green-700">
                ✓ {evidenceList.length} file{evidenceList.length !== 1 ? 's' : ''} submitted
              </p>
              <div className="bg-green-50 border border-green-200 rounded p-3 space-y-2">
                {evidenceList.map((file) => (
              <div key={file.id || file.local_id} className="text-sm text-gray-700 flex items-center gap-2">
                    <CheckCircle className="h-3 w-3 text-green-600 flex-shrink-0" />
                    <span className="font-medium">{file.file_name}</span>
                    {file.duration && <span className="text-gray-500">({file.duration}s)</span>}
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="bg-red-50 border border-red-200 rounded p-3">
              <p className="text-sm text-red-700 font-medium">✗ No evidence files submitted</p>
              <p className="text-xs text-red-600 mt-1">Evidence is required for submission</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Validation Errors */}
      {errors.length > 0 && (
        <Alert variant="destructive">
          <AlertTriangle className="h-4 w-4" />
          <AlertDescription>
            <p className="font-semibold mb-2">Cannot submit yet:</p>
            <ul className="list-disc list-inside space-y-1 text-sm">
              {errors.map((error, idx) => (
                <li key={idx}>{error}</li>
              ))}
            </ul>
          </AlertDescription>
        </Alert>
      )}

      {/* Required Information */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Required Information</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-3 text-sm">
            <div className="flex gap-3">
              <CheckCircle className="h-4 w-4 text-green-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-medium text-gray-900">Evidence Files</p>
                <p className="text-gray-600">Photos and/or videos proving work completion</p>
              </div>
            </div>
            <div className="flex gap-3">
              <AlertCircle className="h-4 w-4 text-blue-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-medium text-gray-900">Review Process</p>
                <p className="text-gray-600">
                  An administrator will review your submission and approve or request changes
                </p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Confirmation */}
      <Card className="border-blue-200 bg-blue-50">
        <CardContent className="pt-6">
          <p className="text-sm text-blue-900">
            By clicking Submit, you confirm that all information and evidence are accurate and
            complete. An administrator will review your submission as soon as possible.
          </p>
        </CardContent>
      </Card>

      {/* Action Buttons */}
      <div className="flex gap-3">
        <Button
          variant="outline"
          onClick={onCancel}
          disabled={isSubmitting}
          className="flex-1"
        >
          Back to Activity
        </Button>
        <Button
          onClick={handleSubmit}
          disabled={!canSubmit || isSubmitting || isLoading}
          className="flex-1 bg-green-600 hover:bg-green-700"
        >
          {isSubmitting ? 'Submitting...' : 'Submit for Review'}
        </Button>
      </div>
    </div>
  )
}
