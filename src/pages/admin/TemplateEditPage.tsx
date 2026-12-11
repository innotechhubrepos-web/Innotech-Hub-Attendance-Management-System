import { logger } from '@/lib/logger'
/**
 * Template Edit Page — Module 13
 *
 * Administrator form for editing existing activity templates.
 * Per API Contract: PATCH /activity-templates/{templateId} accepts { name, event_type }.
 */

import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Loader2, AlertCircle } from 'lucide-react'
import { useTemplateDetail, useUpdateTemplate } from '@/hooks/use-activity-management'
import { PageHeader } from '@/pages/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Alert, AlertDescription } from '@/components/ui/alert'

export function TemplateEditPage() {
  const { templateId } = useParams<{ templateId: string }>()
  const navigate = useNavigate()

  const {
    data: template,
    isLoading: templateLoading,
    error: templateError,
  } = useTemplateDetail(templateId)

  const updateTemplateMutation = useUpdateTemplate(templateId || '')

  const [name, setName] = useState('')
  const [eventType, setEventType] = useState('')

  useEffect(() => {
    if (template) {
      setName(template.name || '')
      setEventType(template.event_type || '')
    }
  }, [template])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!name.trim()) {
      alert('Template name is required')
      return
    }

    try {
      await updateTemplateMutation.mutateAsync({
        name: name.trim(),
        event_type: eventType.trim() || undefined,
      })
      navigate(`/admin/templates/${templateId}`)
    } catch (error) {
      logger.error('Failed to update template:', error)
    }
  }

  if (templateLoading) {
    return (
      <div className="space-y-6 py-8">
        <div className="animate-pulse space-y-4">
          <div className="h-8 w-64 bg-gray-200 rounded" />
          <div className="h-96 bg-gray-200 rounded" />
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

  const isFormValid = name.trim().length > 0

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

      <PageHeader title="Edit Template" description={`Editing: ${template.name}`} />

      <form onSubmit={handleSubmit}>
        <Card>
          <CardHeader>
            <CardTitle>Template Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            {updateTemplateMutation.isError && (
              <Alert variant="destructive">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>
                  {updateTemplateMutation.error?.message ||
                    'Failed to update template. Please try again.'}
                </AlertDescription>
              </Alert>
            )}

            <div className="space-y-2">
              <Label htmlFor="name">
                Template Name <span className="text-red-500">*</span>
              </Label>
              <Input
                id="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Community Cleanup Event"
                required
                disabled={updateTemplateMutation.isPending}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="eventType">Event Type</Label>
              <Input
                id="eventType"
                value={eventType}
                onChange={(e) => setEventType(e.target.value)}
                placeholder="e.g., Workshop, Community Drive"
                disabled={updateTemplateMutation.isPending}
              />
            </div>

            <div className="flex gap-3 pt-4 border-t">
              <Button
                type="submit"
                disabled={!isFormValid || updateTemplateMutation.isPending}
                className="gap-2"
              >
                {updateTemplateMutation.isPending && (
                  <Loader2 className="h-4 w-4 animate-spin" />
                )}
                Save Changes
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => navigate(`/admin/templates/${templateId}`)}
                disabled={updateTemplateMutation.isPending}
              >
                Cancel
              </Button>
            </div>
          </CardContent>
        </Card>
      </form>
    </div>
  )
}
