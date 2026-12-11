/**
 * Activity Reports Page — Phase 3 Module 14
 *
 * Three contract-defined endpoints:
 *  - GET /reports/activity-statistics → counts by status
 *  - GET /reports/activities.xlsx → full export with optional filters
 *  - GET /reports/activities/{activityId}.xlsx → single-activity export
 */

import { useState } from 'react'
import { Download, BarChart3, Loader2, AlertCircle } from 'lucide-react'
import {
  useActivityStatistics,
  useActivitiesXlsx,
  useActivityXlsx,
} from '@/hooks/use-activity-management'
import { PageHeader } from '@/pages/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'

function downloadBlob(blob: Blob, filename: string) {
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  window.URL.revokeObjectURL(url)
}

export function ActivityReportsPage() {
  // Filters for the bulk export
  const [eventId, setEventId] = useState('')
  const [category, setCategory] = useState('')
  const [priority, setPriority] = useState('')
  const [status, setStatus] = useState('')
  const [assignedMember, setAssignedMember] = useState('')
  const [reviewStatus, setReviewStatus] = useState('')

  // Single-activity export
  const [singleActivityId, setSingleActivityId] = useState('')

  const { data: stats, isLoading: statsLoading, error: statsError } = useActivityStatistics()
  const activitiesXlsxMutation = useActivitiesXlsx()
  const activityXlsxMutation = useActivityXlsx()

  async function handleDownloadAll() {
    const params = {
      event_id: eventId || undefined,
      category: category || undefined,
      priority: priority || undefined,
      status: status || undefined,
      assigned_member: assignedMember || undefined,
      review_status: reviewStatus || undefined,
    }
    const blob = await activitiesXlsxMutation.mutateAsync(params)
    downloadBlob(blob, 'activities.xlsx')
  }

  async function handleDownloadSingle() {
    if (!singleActivityId.trim()) return
    const blob = await activityXlsxMutation.mutateAsync(singleActivityId.trim())
    downloadBlob(blob, `activity-${singleActivityId.trim()}.xlsx`)
  }

  const statCards = stats
    ? [
        { label: 'Total', value: stats.total_activities },
        { label: 'Assigned', value: stats.assigned },
        { label: 'In Progress', value: stats.in_progress },
        { label: 'Under Review', value: stats.under_review },
        { label: 'Verified', value: stats.verified },
        { label: 'Needs Changes', value: stats.needs_changes },
        { label: 'Cancelled', value: stats.cancelled },
      ]
    : []

  return (
    <div className="space-y-6 py-8">
      <PageHeader
        title="Activity Reports"
        description="View activity statistics and download Excel reports"
      />

      {/* Statistics */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <BarChart3 className="h-5 w-5" />
            Activity Statistics
          </CardTitle>
        </CardHeader>
        <CardContent>
          {statsLoading && (
            <div className="flex items-center gap-2 text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin" />
              Loading statistics…
            </div>
          )}
          {statsError && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>Failed to load activity statistics.</AlertDescription>
            </Alert>
          )}
          {stats && (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
              {statCards.map(({ label, value }) => (
                <div key={label} className="rounded-lg border p-3 text-center">
                  <p className="text-2xl font-bold">{value}</p>
                  <p className="text-xs text-muted-foreground">{label}</p>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Bulk Excel Export */}
      <Card>
        <CardHeader>
          <CardTitle>Download All Activities (Excel)</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {activitiesXlsxMutation.isError && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>Failed to download report. Please try again.</AlertDescription>
            </Alert>
          )}

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div className="space-y-1.5">
              <Label htmlFor="eventId">Session ID (Optional)</Label>
              <Input
                id="eventId"
                placeholder="Filter by session"
                value={eventId}
                onChange={(e) => setEventId(e.target.value)}
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="category">Category</Label>
              <Select value={category} onValueChange={setCategory}>
                <SelectTrigger id="category">
                  <SelectValue placeholder="All categories" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All categories</SelectItem>
                  <SelectItem value="training">Training</SelectItem>
                  <SelectItem value="community_service">Community Service</SelectItem>
                  <SelectItem value="event_support">Event Support</SelectItem>
                  <SelectItem value="administrative">Administrative</SelectItem>
                  <SelectItem value="other">Other</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="priority">Priority</Label>
              <Select value={priority} onValueChange={setPriority}>
                <SelectTrigger id="priority">
                  <SelectValue placeholder="All priorities" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All priorities</SelectItem>
                  <SelectItem value="LOW">Low</SelectItem>
                  <SelectItem value="MEDIUM">Medium</SelectItem>
                  <SelectItem value="HIGH">High</SelectItem>
                  <SelectItem value="CRITICAL">Critical</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="status">Status</Label>
              <Select value={status} onValueChange={setStatus}>
                <SelectTrigger id="status">
                  <SelectValue placeholder="All statuses" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All statuses</SelectItem>
                  <SelectItem value="ASSIGNED">Assigned</SelectItem>
                  <SelectItem value="IN_PROGRESS">In Progress</SelectItem>
                  <SelectItem value="UNDER_REVIEW">Under Review</SelectItem>
                  <SelectItem value="VERIFIED">Verified</SelectItem>
                  <SelectItem value="NEEDS_CHANGES">Needs Changes</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="assignedMember">Assigned Member ID</Label>
              <Input
                id="assignedMember"
                placeholder="Optional"
                value={assignedMember}
                onChange={(e) => setAssignedMember(e.target.value)}
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="reviewStatus">Review Status</Label>
              <Select value={reviewStatus} onValueChange={setReviewStatus}>
                <SelectTrigger id="reviewStatus">
                  <SelectValue placeholder="All" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All</SelectItem>
                  <SelectItem value="VERIFIED">Verified</SelectItem>
                  <SelectItem value="NEEDS_CHANGES">Needs Changes</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          <Button
            onClick={handleDownloadAll}
            disabled={activitiesXlsxMutation.isPending}
            className="gap-2"
          >
            {activitiesXlsxMutation.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Download className="h-4 w-4" />
            )}
            Download activities.xlsx
          </Button>
        </CardContent>
      </Card>

      {/* Single Activity Export */}
      <Card>
        <CardHeader>
          <CardTitle>Download Single Activity (Excel)</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {activityXlsxMutation.isError && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>Failed to download report. Please try again.</AlertDescription>
            </Alert>
          )}

          <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
            <div className="flex-1 space-y-1.5">
              <Label htmlFor="singleActivityId">Activity ID</Label>
              <Input
                id="singleActivityId"
                placeholder="Enter activity ID"
                value={singleActivityId}
                onChange={(e) => setSingleActivityId(e.target.value)}
              />
            </div>
            <Button
              onClick={handleDownloadSingle}
              disabled={!singleActivityId.trim() || activityXlsxMutation.isPending}
              className="gap-2"
            >
              {activityXlsxMutation.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Download className="h-4 w-4" />
              )}
              Download
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
