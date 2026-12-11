/**
 * Progress History Display Component — Phase 3: Reusable Components
 * Milestone 14 — Display single timeline entry with full details
 */

import { MessageSquare } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { EvidenceDisplay } from './EvidenceDisplay'

interface ProgressHistoryEntry {
  id: string
  author?: string
  timestamp: string
  description: string
  status?: string
  evidence?: Array<{
    id: string
    filename: string
    file_type: string
    file_size?: number
    upload_date?: string
    url?: string
  }>
  feedback?: string
  hours_spent?: number
  notes?: string
}

interface ProgressHistoryDisplayProps {
  entry: ProgressHistoryEntry
  isLoading?: boolean
}

function getStatusBadgeColor(status?: string): string {
  switch (status) {
    case 'in_progress':
      return 'bg-blue-100 text-blue-800'
    case 'completed':
      return 'bg-green-100 text-green-800'
    case 'needs_revision':
      return 'bg-amber-100 text-amber-800'
    default:
      return 'bg-gray-100 text-gray-800'
  }
}

function formatStatus(status?: string): string {
  switch (status) {
    case 'in_progress':
      return 'In Progress'
    case 'completed':
      return 'Completed'
    case 'needs_revision':
      return 'Needs Revision'
    default:
      return status || 'Unknown'
  }
}

export function ProgressHistoryDisplay({
  entry,
  isLoading = false,
}: ProgressHistoryDisplayProps) {
  if (isLoading) {
    return (
      <Card className="animate-pulse">
        <CardContent className="pt-6 space-y-3">
          <div className="h-4 bg-gray-200 rounded w-1/4" />
          <div className="h-3 bg-gray-100 rounded w-1/3" />
          <div className="h-20 bg-gray-100 rounded" />
        </CardContent>
      </Card>
    )
  }

  return (
    <Card>
      <CardContent className="pt-6 space-y-4">
        {/* Header with author and timestamp */}
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="font-semibold text-gray-900">
              {entry.author || 'You'}
            </p>
            <p className="text-sm text-gray-600">
              {new Date(entry.timestamp).toLocaleString()}
            </p>
          </div>
          {entry.status && (
            <Badge className={getStatusBadgeColor(entry.status)}>
              {formatStatus(entry.status)}
            </Badge>
          )}
        </div>

        {/* Main description */}
        <div>
          <p className="text-gray-700 whitespace-pre-wrap">
            {entry.description}
          </p>
        </div>

        {/* Metadata section */}
        <div className="grid grid-cols-2 gap-4 text-sm">
          {entry.hours_spent !== undefined && entry.hours_spent !== null && (
            <div>
              <p className="text-gray-600">Hours Spent</p>
              <p className="font-medium text-gray-900">{entry.hours_spent} hrs</p>
            </div>
          )}
          {entry.notes && (
            <div className="col-span-2">
              <p className="text-gray-600 mb-1">Notes</p>
              <p className="text-gray-700 whitespace-pre-wrap">
                {entry.notes}
              </p>
            </div>
          )}
        </div>

        {/* Evidence section */}
        {entry.evidence && entry.evidence.length > 0 && (
          <div className="border-t pt-4">
            <p className="text-sm font-semibold text-gray-900 mb-3">
              Evidence ({entry.evidence.length})
            </p>
            <EvidenceDisplay evidence={entry.evidence} inline />
          </div>
        )}

        {/* Feedback section */}
        {entry.feedback && (
          <div className="border-t border-blue-200 bg-blue-50 p-4 rounded-md">
            <div className="flex items-start gap-2">
              <MessageSquare className="h-4 w-4 text-blue-600 flex-shrink-0 mt-0.5" />
              <div className="flex-1">
                <p className="text-xs font-semibold text-blue-900 mb-1">
                  Review Feedback
                </p>
                <p className="text-sm text-blue-800 whitespace-pre-wrap">
                  {entry.feedback}
                </p>
              </div>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
