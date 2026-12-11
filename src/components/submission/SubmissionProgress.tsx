/**
 * Submission Progress Component — Milestone 16: Phase 2
 *
 * Displays progress during submission process.
 * Shows:
 * - Submission in progress indicator
 * - Prevents duplicate submissions
 * - Success confirmation
 * - Error handling
 */

import { CheckCircle, Loader2, AlertCircle } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'

interface SubmissionProgressProps {
  status: 'idle' | 'submitting' | 'success' | 'error'
  message?: string
  error?: string
  onDismiss?: () => void
}

export function SubmissionProgress({
  status,
  message,
  error,
  onDismiss,
}: SubmissionProgressProps) {
  if (status === 'idle') {
    return null
  }

  return (
    <Card
      className={
        status === 'success'
          ? 'border-green-200 bg-green-50'
          : status === 'error'
            ? 'border-red-200 bg-red-50'
            : 'border-blue-200 bg-blue-50'
      }
    >
      <CardContent className="pt-6">
        <div className="flex gap-4">
          {status === 'submitting' && (
            <Loader2 className="h-6 w-6 text-blue-600 animate-spin flex-shrink-0 mt-0.5" />
          )}
          {status === 'success' && (
            <CheckCircle className="h-6 w-6 text-green-600 flex-shrink-0 mt-0.5" />
          )}
          {status === 'error' && (
            <AlertCircle className="h-6 w-6 text-red-600 flex-shrink-0 mt-0.5" />
          )}

          <div className="flex-1 min-w-0">
            {status === 'submitting' && (
              <div className="space-y-2">
                <p className="font-semibold text-blue-900">Submitting Activity...</p>
                <p className="text-sm text-blue-800">
                  {message || 'Your submission is being processed. Please wait...'}
                </p>
              </div>
            )}

            {status === 'success' && (
              <div className="space-y-2">
                <p className="font-semibold text-green-900">Submission Successful!</p>
                <p className="text-sm text-green-800">
                  {message ||
                    'Your activity has been submitted for review. You will be notified when the administrator reviews it.'}
                </p>
              </div>
            )}

            {status === 'error' && (
              <div className="space-y-2">
                <p className="font-semibold text-red-900">Submission Failed</p>
                <p className="text-sm text-red-800">{error || 'An error occurred during submission.'}</p>
              </div>
            )}
          </div>

          {status === 'success' && onDismiss && (
            <Button
              variant="outline"
              size="sm"
              onClick={onDismiss}
              className="flex-shrink-0 ml-4"
            >
              Done
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
