import { logger } from '@/lib/logger'
/**
 * Template Create Page — Module 13
 *
 * Administrator form for creating new activity templates.
 * Per API Contract: POST /activity-templates body is { name, event_type, activities[] }.
 */

import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowLeft, Loader2, Plus, X } from 'lucide-react'
import { useCreateTemplate } from '@/hooks/use-activity-management'
import { PageHeader } from '@/pages/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Alert, AlertDescription } from '@/components/ui/alert'

interface ActivityEntry {
  title: string
  category: string
  priority: string
}

export function TemplateCreatePage() {
  const navigate = useNavigate()
  const createTemplateMutation = useCreateTemplate()

  const [name, setName] = useState('')
  const [eventType, setEventType] = useState('')
  const [activities, setActivities] = useState<ActivityEntry[]>([
    { title: '', category: '', priority: 'MEDIUM' },
  ])

  const [lastSubmitTime, setLastSubmitTime] = useState(0)

  const handleActivityChange = (index: number, field: keyof ActivityEntry, value: string) => {
    setActivities((prev) =>
      prev.map((a, i) => (i === index ? { ...a, [field]: value } : a)),
    )
  }

  const handleAddActivity = () => {
    setActivities((prev) => [...prev, { title: '', category: '', priority: 'MEDIUM' }])
  }

  const handleRemoveActivity = (index: number) => {
    if (activities.length === 1) return
    setActivities((prev) => prev.filter((_, i) => i !== index))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    const now = Date.now()
    if (now - lastSubmitTime < 5000) return

    if (!name.trim()) {
      alert('Template name is required')
      return
    }
    if (!eventType.trim()) {
      alert('Event type is required')
      return
    }
    const validActivities = activities.filter((a) => a.title.trim())
    if (validActivities.length === 0) {
      alert('At least one activity with a title is required')
      return
    }

    setLastSubmitTime(now)

    try {
      await createTemplateMutation.mutateAsync({
        name: name.trim(),
        event_type: eventType.trim(),
        items: validActivities.map((a, index) => ({
          title: a.title.trim(),
          category: a.category.trim() || 'General',
          priority: a.priority,
          display_order: index + 1,
        })),
      })
      navigate('/admin/templates')
    } catch (error) {
      logger.error('Failed to create template:', error)
    }
  }

  const isFormValid = name.trim().length > 0 && eventType.trim().length > 0

  return (
    <div className="space-y-6 py-8">
      <Button variant="ghost" onClick={() => navigate('/admin/templates')} className="mb-4">
        <ArrowLeft className="h-4 w-4 mr-2" />
        Back to Templates
      </Button>

      <PageHeader
        title="Create Template"
        description="Create a reusable activity template for standardized task creation"
      />

      <form onSubmit={handleSubmit}>
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Template Information</CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              {createTemplateMutation.isError && (
                <Alert variant="destructive">
                  <AlertDescription>
                    {createTemplateMutation.error?.message ||
                      'Failed to create template. Please try again.'}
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
                  disabled={createTemplateMutation.isPending}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="eventType">
                  Event Type <span className="text-red-500">*</span>
                </Label>
                <Input
                  id="eventType"
                  value={eventType}
                  onChange={(e) => setEventType(e.target.value)}
                  placeholder="e.g., Workshop, Community Drive, Training"
                  required
                  disabled={createTemplateMutation.isPending}
                />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Activities</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm text-gray-600">
                Define at least one activity. Each activity requires a title.
              </p>

              {activities.map((activity, index) => (
                <div key={index} className="flex gap-3 items-start p-3 border rounded-lg">
                  <span className="text-sm font-medium text-gray-500 pt-2 w-6">{index + 1}.</span>
                  <div className="flex-1 space-y-2">
                    <Input
                      value={activity.title}
                      onChange={(e) => handleActivityChange(index, 'title', e.target.value)}
                      placeholder="Activity title *"
                      disabled={createTemplateMutation.isPending}
                    />
                    <div className="flex gap-2">
                      <Input
                        value={activity.category}
                        onChange={(e) => handleActivityChange(index, 'category', e.target.value)}
                        placeholder="Category (e.g., Logistics)"
                        disabled={createTemplateMutation.isPending}
                        className="flex-1"
                      />
                      <Input
                        value={activity.priority}
                        onChange={(e) => handleActivityChange(index, 'priority', e.target.value)}
                        placeholder="Priority (e.g., HIGH)"
                        disabled={createTemplateMutation.isPending}
                        className="flex-1"
                      />
                    </div>
                  </div>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => handleRemoveActivity(index)}
                    disabled={activities.length === 1 || createTemplateMutation.isPending}
                    className="mt-1"
                  >
                    <X className="h-4 w-4" />
                  </Button>
                </div>
              ))}

              <Button
                type="button"
                variant="outline"
                onClick={handleAddActivity}
                disabled={createTemplateMutation.isPending}
                className="gap-2"
              >
                <Plus className="h-4 w-4" />
                Add Activity
              </Button>
            </CardContent>
          </Card>

          <div className="flex gap-3">
            <Button
              type="submit"
              disabled={!isFormValid || createTemplateMutation.isPending}
              className="gap-2"
            >
              {createTemplateMutation.isPending && (
                <Loader2 className="h-4 w-4 animate-spin" />
              )}
              Create Template
            </Button>
            <Button
              type="button"
              variant="outline"
              onClick={() => navigate('/admin/templates')}
              disabled={createTemplateMutation.isPending}
            >
              Cancel
            </Button>
          </div>
        </div>
      </form>
    </div>
  )
}
