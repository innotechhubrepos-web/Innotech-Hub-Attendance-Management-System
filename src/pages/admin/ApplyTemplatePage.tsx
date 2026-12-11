import { logger } from '@/lib/logger'
/**
 * Apply Template Page — Module 13
 *
 * Administrator workflow for applying a template to generate activities.
 * Per API Contract: POST /activity-templates/{templateId}/apply with { event_id }.
 * Response: { activities_created: number }.
 */

import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, AlertCircle, Loader2, CheckCircle } from 'lucide-react'
import { useTemplateDetail, useApplyTemplate } from '@/hooks/use-activity-management'
import { PageHeader } from '@/pages/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Alert, AlertDescription } from '@/components/ui/alert'

export function ApplyTemplatePage() {
  const { templateId } = useParams<{ templateId: string }>()
  const navigate = useNavigate()

  const {
    data: template,
    isLoading: templateLoading,
    error: templateError,
  } = useTemplateDetail(templateId)

  const applyTemplateMutation = useApplyTemplate()

  const [eventId, setEventId] = useState('')
  const [activitiesCreated, setActivitiesCreated] = useState<number | null>(null)

  const handleApply = async () => {
    if (!templateId || !eventId.trim()) return

    try {
      const result = await applyTemplateMutation.mutateAsync({
        templateId,
        event_id: eventId.trim(),
      })
      setActivitiesCreated(result.activities_created)
    } catch (error) {
      logger.error('Failed to apply template:', error)
    }
  }

  if (templateLoading) {
    return (
      <div className="space-y-6 py-8">
        <div className="animate-pulse space-y-4">
          <div className="h-8 w-64 bg-gray-200 rounded" />
          <div className="h-64 bg-gray-200 rounded" />
        </div>
      </div>
    )
  }

  if (templateError || !template) {
    return (
      <div className="space-y-6 py-8">
        <Button variant="ghost" onClick={() => navigate('/admin/templates')} className="mb-4">
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Templates
        </Button>

        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>Failed to load template. Please try again.</AlertDescription>
        </Alert>
      </div>
    )
  }

  if (activitiesCreated !== null) {
    return (
      <div className="space-y-6 py-8">
        <Card className="border-green-200 bg-green-50">
          <CardContent className="pt-6">
            <div className="flex items-center gap-4 mb-4">
              <div className="h-12 w-12 rounded-full bg-green-100 flex items-center justify-center">
                <CheckCircle className="h-6 w-6 text-green-600" />
              </div>
              <div>
                <h2 className="text-xl font-semibold text-green-900">Template Applied Successfully!</h2>
                <p className="text-sm text-green-700">
                  {activitiesCreated} activities were created as drafts.
                </p>
              </div>
            </div>

            <div className="space-y-2 mb-6 p-4 bg-white rounded-lg">
              <div>
                <label className="text-sm font-medium text-gray-600">Template Used</label>
                <p className="text-sm">{template.name}</p>
              </div>
              <div>
                <label className="text-sm font-medium text-gray-600">Event ID</label>
                <p className="text-sm font-mono">{eventId}</p>
              </div>
              <div>
                <label className="text-sm font-medium text-gray-600">Activities Created</label>
                <p className="text-sm font-semibold">{activitiesCreated}</p>
              </div>
            </div>

            <div className="flex gap-3">
              <Button onClick={() => navigate('/admin/activities')}>Go to Activities</Button>
              <Button variant="outline" onClick={() => navigate('/admin/templates')}>
                Back to Templates
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="space-y-6 py-8">
      <Button
        variant="ghost"
        onClick={() => navigate(`/admin/templates/${templateId}`)}
        className="mb-4"
      >
        <ArrowLeft className="h-4 w-4 mr-2" />
        Back to Template
      </Button>

      <PageHeader
        title="Apply Template"
        description="Generate activities from this template for a specific event"
      />

      {applyTemplateMutation.isError && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            {applyTemplateMutation.error?.message || 'Failed to apply template. Please try again.'}
          </AlertDescription>
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Template: {template.name}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <p className="text-sm text-gray-600">
            <span className="font-medium">Event Type:</span> {template.event_type}
          </p>
          <p className="text-sm text-gray-600">
            <span className="font-medium">Activities:</span> {template.activities.length}
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Apply to Event</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <Alert>
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              Applying this template will create {template.activities.length} draft activities for
              the specified event. Drafts can be edited and published by administrators.
            </AlertDescription>
          </Alert>

          <div className="space-y-2">
            <Label htmlFor="eventId">
              Event ID <span className="text-red-500">*</span>
            </Label>
            <Input
              id="eventId"
              value={eventId}
              onChange={(e) => setEventId(e.target.value)}
              placeholder="Enter event ID"
              disabled={applyTemplateMutation.isPending}
            />
          </div>

          <div className="flex gap-3">
            <Button
              onClick={handleApply}
              disabled={!eventId.trim() || applyTemplateMutation.isPending}
              className="gap-2"
            >
              {applyTemplateMutation.isPending ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Applying...
                </>
              ) : (
                'Apply Template'
              )}
            </Button>
            <Button
              variant="outline"
              onClick={() => navigate(`/admin/templates/${templateId}`)}
              disabled={applyTemplateMutation.isPending}
            >
              Cancel
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
