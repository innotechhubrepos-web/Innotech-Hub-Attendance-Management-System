/**
 * Progress Update Form Component — Phase 2: Pages & Workflows
 * Milestone 14 — Submit progress updates on assigned activities
 * 
 * Module 4: Updated per API Contract
 * POST /assignments/{assignmentId}/progress
 * Request: { title: string, description: string }
 */

import { useState } from 'react'
import { Loader2, AlertCircle, CheckCircle } from 'lucide-react'
import { useAddProgressUpdate } from '@/hooks'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Textarea } from '@/components/ui/textarea'
import { Input } from '@/components/ui/input'

interface ProgressUpdateFormProps {
  assignmentId: string
  onSuccess?: () => void
}

export function ProgressUpdateForm({
  assignmentId,
  onSuccess,
}: ProgressUpdateFormProps) {
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [showSuccess, setShowSuccess] = useState(false)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [lastSubmitTime, setLastSubmitTime] = useState(0)

  const mutation = useAddProgressUpdate(assignmentId)

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {}

    if (!title.trim()) {
      newErrors.title = 'Title is required'
    } else if (title.trim().length < 3) {
      newErrors.title = 'Title must be at least 3 characters'
    }

    if (!description.trim()) {
      newErrors.description = 'Description is required'
    } else if (description.trim().length < 5) {
      newErrors.description = 'Description must be at least 5 characters'
    }

    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    // Duplicate submission prevention (5 second throttle)
    if (Date.now() - lastSubmitTime < 5000) {
      setErrors({ submit: 'Please wait a few seconds before submitting again' })
      return
    }

    if (!validateForm()) {
      return
    }

    setLastSubmitTime(Date.now())

    mutation.mutate(
      {
        title: title.trim(),
        description: description.trim(),
      },
      {
        onSuccess: () => {
          // Reset form and show success
          setTitle('')
          setDescription('')
          setErrors({})
          setShowSuccess(true)
          setTimeout(() => setShowSuccess(false), 3000)
          onSuccess?.()
        },
        onError: (error) => {
          setErrors({
            submit: error.message || 'Failed to submit progress update. Please try again.',
          })
        },
      }
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Add Progress Update</CardTitle>
        <CardDescription>
          Share your progress on this activity
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Success Message */}
          {showSuccess && (
            <Alert className="border-green-200 bg-green-50">
              <CheckCircle className="h-4 w-4 text-green-600" />
              <AlertDescription className="text-green-800 ml-2">
                Progress update submitted successfully!
              </AlertDescription>
            </Alert>
          )}

          {/* Error Message */}
          {errors.submit && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                {errors.submit}
              </AlertDescription>
            </Alert>
          )}

          {/* Title */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Title <span className="text-red-600">*</span>
            </label>
            <Input
              type="text"
              value={title}
              onChange={(e) => {
                setTitle(e.target.value)
                if (errors.title) {
                  setErrors((prev) => ({ ...prev, title: '' }))
                }
              }}
              placeholder="e.g., Stage Preparation, Equipment Setup"
              className={errors.title ? 'border-red-500' : ''}
              disabled={mutation.isPending}
            />
            {errors.title && (
              <p className="text-xs text-red-600 mt-1">{errors.title}</p>
            )}
          </div>

          {/* Description */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Description <span className="text-red-600">*</span>
            </label>
            <Textarea
              value={description}
              onChange={(e) => {
                setDescription(e.target.value)
                if (errors.description) {
                  setErrors((prev) => ({ ...prev, description: '' }))
                }
              }}
              placeholder="What have you accomplished? What challenges did you face?"
              className={errors.description ? 'border-red-500' : ''}
              rows={4}
              disabled={mutation.isPending}
            />
            {errors.description && (
              <p className="text-xs text-red-600 mt-1">{errors.description}</p>
            )}
          </div>

          {/* Submit Button */}
          <div className="flex gap-2 pt-2">
            <Button
              type="submit"
              disabled={mutation.isPending}
              className="flex-1"
            >
              {mutation.isPending && (
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              )}
              {mutation.isPending ? 'Submitting...' : 'Submit Update'}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
