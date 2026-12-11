/**
 * Template Create Form Component — Milestone 17
 * 
 * Form for creating new activity templates.
 * Features:
 * - All template fields with validation
 * - Client-side field-level error display
 * - Duplicate submission prevention (5-second throttle)
 * - Backend error handling with user-friendly messages
 * - Form data retention on error
 * - Loading state during submission
 */

import { useState, useCallback } from 'react'
import { AlertCircle, Check, Loader2 } from 'lucide-react'
import { useCreateTemplate } from '@/hooks/use-activity-management'
import {
  validateTemplateName,
  validateTemplateDescription,
  validateCategory,
  validatePriority,
  validateHours,
  validateSuggestedGuidance,
} from '@/lib/template-validation'
import { normalizeApiError } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Label } from '@/components/ui/label'

interface TemplateCreateFormProps {
  onSuccess?: (templateId: string) => void
}

export function TemplateCreateForm({ onSuccess }: TemplateCreateFormProps) {
  const mutation = useCreateTemplate()

  // Form state
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    category: '',
    priority: 'medium',
    hours_estimate: '',
    suggested_guidance: '',
    evidence_requirements: [] as Array<{ type: string; required: boolean; description?: string }>,
  })

  // Field errors
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})

  // UI state
  const [successMessage, setSuccessMessage] = useState('')
  const [apiError, setApiError] = useState('')
  const [isThrottled, setIsThrottled] = useState(false)

  // Handle field change with validation
  const handleFieldChange = useCallback(
    (field: string, value: string | number) => {
      setFormData((prev) => ({ ...prev, [field]: value }))
      setFieldErrors((prev) => {
        const newErrors = { ...prev }
        delete newErrors[field]
        return newErrors
      })
      setApiError('')
    },
    [],
  )

  // Validate individual field
  const validateField = (field: string, value: unknown): string | null => {
    switch (field) {
      case 'name':
        return validateTemplateName(String(value)).error || null
      case 'description':
        return validateTemplateDescription(String(value)).error || null
      case 'category':
        return validateCategory(String(value)).error || null
      case 'priority':
        return validatePriority(String(value)).error || null
      case 'hours_estimate': {
        const numValue = typeof value === 'string' ? parseFloat(value) : (value as number | undefined)
        return validateHours(numValue).error || null
      }
      case 'suggested_guidance':
        return validateSuggestedGuidance(String(value) || undefined).error || null
      default:
        return null
    }
  }

  // Validate entire form
  const validateForm = (): boolean => {
    const errors: Record<string, string> = {}

    const nameError = validateField('name', formData.name)
    if (nameError) errors.name = nameError

    const descError = validateField('description', formData.description)
    if (descError) errors.description = descError

    const catError = validateField('category', formData.category)
    if (catError) errors.category = catError

    const priError = validateField('priority', formData.priority)
    if (priError) errors.priority = priError

    if (formData.hours_estimate) {
      const hourError = validateField('hours_estimate', formData.hours_estimate)
      if (hourError) errors.hours_estimate = hourError
    }

    if (formData.suggested_guidance) {
      const guidError = validateField('suggested_guidance', formData.suggested_guidance)
      if (guidError) errors.suggested_guidance = guidError
    }

    setFieldErrors(errors)
    return Object.keys(errors).length === 0
  }

  // Handle form submit
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    // Throttle to prevent duplicate submissions
    if (isThrottled) {
      return
    }

    // Validate form
    if (!validateForm()) {
      setApiError('Please fix the errors below before submitting')
      return
    }

    setIsThrottled(true)
    setApiError('')
    setSuccessMessage('')

    try {
      const payload = {
        name: formData.name.trim(),
        event_type: formData.category || 'General',
        items: [] as Array<{ title: string; category: string; priority: string; display_order: number }>,
      }

      const result = await mutation.mutateAsync(payload)

      setSuccessMessage('Template created successfully!')
      setFormData({
        name: '',
        description: '',
        category: '',
        priority: 'medium',
        hours_estimate: '',
        suggested_guidance: '',
        evidence_requirements: [],
      })

      // Call success callback after brief delay
      setTimeout(() => {
        onSuccess?.(result.template_id)
      }, 1500)
    } catch (error) {
      const apiErr = normalizeApiError(error)
      setApiError(apiErr.message || 'Failed to create template. Please try again.')
    } finally {
      // Remove throttle after 5 seconds
      setTimeout(() => {
        setIsThrottled(false)
      }, 5000)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* Success Message */}
      {successMessage && (
        <Alert className="bg-green-50 border-green-200">
          <Check className="h-4 w-4 text-green-600" />
          <AlertDescription className="text-green-800">{successMessage}</AlertDescription>
        </Alert>
      )}

      {/* API Error */}
      {apiError && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{apiError}</AlertDescription>
        </Alert>
      )}

      {/* Basic Information */}
      <Card>
        <CardHeader>
          <CardTitle>Basic Information</CardTitle>
          <CardDescription>Template name, description, and category</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {/* Name */}
          <div className="space-y-2">
            <Label htmlFor="name">
              Template Name <span className="text-red-600">*</span>
            </Label>
            <Input
              id="name"
              placeholder="e.g., Community Cleanup Setup"
              value={formData.name}
              onChange={(e) => handleFieldChange('name', e.target.value)}
              disabled={mutation.isPending}
              maxLength={255}
              aria-invalid={!!fieldErrors.name}
              aria-describedby={fieldErrors.name ? 'name-error' : undefined}
            />
            {fieldErrors.name && (
              <p id="name-error" className="text-sm text-red-600">
                {fieldErrors.name}
              </p>
            )}
            <p className="text-xs text-muted-foreground">
              {formData.name.length}/255 characters
            </p>
          </div>

          {/* Description */}
          <div className="space-y-2">
            <Label htmlFor="description">
              Description <span className="text-red-600">*</span>
            </Label>
            <Textarea
              id="description"
              placeholder="Describe what this template is for..."
              value={formData.description}
              onChange={(e) => handleFieldChange('description', e.target.value)}
              disabled={mutation.isPending}
              maxLength={1000}
              rows={4}
              aria-invalid={!!fieldErrors.description}
              aria-describedby={fieldErrors.description ? 'description-error' : undefined}
            />
            {fieldErrors.description && (
              <p id="description-error" className="text-sm text-red-600">
                {fieldErrors.description}
              </p>
            )}
            <p className="text-xs text-muted-foreground">
              {formData.description.length}/1000 characters
            </p>
          </div>

          {/* Category */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="category">
                Category <span className="text-red-600">*</span>
              </Label>
              <Select
                value={formData.category}
                onValueChange={(value) => handleFieldChange('category', value)}
                disabled={mutation.isPending}
              >
                <SelectTrigger
                  id="category"
                  aria-invalid={!!fieldErrors.category}
                  aria-describedby={fieldErrors.category ? 'category-error' : undefined}
                >
                  <SelectValue placeholder="Select category" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="training">Training</SelectItem>
                  <SelectItem value="community_service">Community Service</SelectItem>
                  <SelectItem value="event_support">Event Support</SelectItem>
                  <SelectItem value="administrative">Administrative</SelectItem>
                  <SelectItem value="other">Other</SelectItem>
                </SelectContent>
              </Select>
              {fieldErrors.category && (
                <p id="category-error" className="text-sm text-red-600">
                  {fieldErrors.category}
                </p>
              )}
            </div>

            {/* Priority */}
            <div className="space-y-2">
              <Label htmlFor="priority">
                Priority <span className="text-red-600">*</span>
              </Label>
              <Select
                value={formData.priority}
                onValueChange={(value) => handleFieldChange('priority', value)}
                disabled={mutation.isPending}
              >
                <SelectTrigger
                  id="priority"
                  aria-invalid={!!fieldErrors.priority}
                  aria-describedby={fieldErrors.priority ? 'priority-error' : undefined}
                >
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="low">Low</SelectItem>
                  <SelectItem value="medium">Medium</SelectItem>
                  <SelectItem value="high">High</SelectItem>
                  <SelectItem value="urgent">Urgent</SelectItem>
                </SelectContent>
              </Select>
              {fieldErrors.priority && (
                <p id="priority-error" className="text-sm text-red-600">
                  {fieldErrors.priority}
                </p>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Estimation and Guidance */}
      <Card>
        <CardHeader>
          <CardTitle>Estimation and Guidance</CardTitle>
          <CardDescription>Hours estimate and suggested guidance</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {/* Hours Estimate */}
          <div className="space-y-2">
            <Label htmlFor="hours">Estimated Hours</Label>
            <Input
              id="hours"
              type="number"
              placeholder="e.g., 4"
              min="0"
              max="1000"
              step="0.5"
              value={formData.hours_estimate}
              onChange={(e) => handleFieldChange('hours_estimate', e.target.value)}
              disabled={mutation.isPending}
              aria-invalid={!!fieldErrors.hours_estimate}
              aria-describedby={fieldErrors.hours_estimate ? 'hours-error' : undefined}
            />
            {fieldErrors.hours_estimate && (
              <p id="hours-error" className="text-sm text-red-600">
                {fieldErrors.hours_estimate}
              </p>
            )}
          </div>

          {/* Suggested Guidance */}
          <div className="space-y-2">
            <Label htmlFor="guidance">Suggested Guidance</Label>
            <Textarea
              id="guidance"
              placeholder="Tips, best practices, or important notes for volunteers..."
              value={formData.suggested_guidance}
              onChange={(e) => handleFieldChange('suggested_guidance', e.target.value)}
              disabled={mutation.isPending}
              maxLength={2000}
              rows={4}
              aria-invalid={!!fieldErrors.suggested_guidance}
              aria-describedby={fieldErrors.suggested_guidance ? 'guidance-error' : undefined}
            />
            {fieldErrors.suggested_guidance && (
              <p id="guidance-error" className="text-sm text-red-600">
                {fieldErrors.suggested_guidance}
              </p>
            )}
            <p className="text-xs text-muted-foreground">
              {formData.suggested_guidance.length}/2000 characters
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Form Actions */}
      <div className="flex gap-2 justify-end">
        <Button
          type="button"
          variant="outline"
          onClick={() => {
            setFormData({
              name: '',
              description: '',
              category: '',
              priority: 'medium',
              hours_estimate: '',
              suggested_guidance: '',
              evidence_requirements: [],
            })
            setFieldErrors({})
            setApiError('')
          }}
          disabled={mutation.isPending}
        >
          Clear
        </Button>
        <Button type="submit" disabled={mutation.isPending || isThrottled}>
          {mutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
          {mutation.isPending ? 'Creating...' : 'Create Template'}
        </Button>
      </div>
    </form>
  )
}
