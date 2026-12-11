import { useEffect, useState } from 'react'
import { useForm } from 'react-hook-form'
import { AlertCircle } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  getCategoryLabel,
  getPriorityLabel,
  validateActivityCreation,
} from '@/lib/activity-utils'
import { isApiError } from '@/lib/api'
import type { ActivityCategory, ActivityPriority } from '@/types/activity'
import type { EventSummary } from '@/types/event'

/**
 * Shared create/edit form for an activity.
 *
 * Create and edit previously had no common component — an edit screen did not
 * exist at all, and building a second inline form would have guaranteed the two
 * drifted apart on validation and field sets. One component, two modes.
 */

export interface ActivityFormValues {
  title: string
  description: string
  category: ActivityCategory
  priority: ActivityPriority
  session_id?: string  // Session link (optional)
  start_date?: string
  due_date?: string
  estimated_hours?: number
  instructions?: string
}

/** Derived from the ActivityCategory union so the two cannot drift apart. */
const CATEGORIES: ActivityCategory[] = [
  'training',
  'community_service',
  'event_support',
  'administrative',
  'other',
]

const PRIORITIES: ActivityPriority[] = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']

export interface ActivityFormProps {
  mode: 'create' | 'edit'
  initialValues?: Partial<ActivityFormValues>
  onSubmit: (values: ActivityFormValues) => Promise<void> | void
  onCancel: () => void
  isSubmitting?: boolean
  /** Normalised API error from the mutation, surfaced inline. */
  error?: unknown
  submitLabel?: string
  /** Available sessions for linking activity (optional) */
  sessions?: EventSummary[]
  /** Whether sessions are loading */
  sessionsLoading?: boolean
}

export function ActivityForm({
  mode,
  initialValues,
  onSubmit,
  onCancel,
  isSubmitting = false,
  error,
  submitLabel,
  sessions,
  sessionsLoading = false,
}: ActivityFormProps) {
  const [validationErrors, setValidationErrors] = useState<string[]>([])

  const { register, handleSubmit, watch, setValue, reset } = useForm<ActivityFormValues>({
    defaultValues: {
      title: '',
      description: '',
      category: 'other',
      priority: 'MEDIUM',
      ...initialValues,
    },
  })

  // Edit mode loads asynchronously, so the form must adopt the record once it
  // arrives rather than staying on the empty defaults it mounted with.
  useEffect(() => {
    if (initialValues) {
      reset({
        title: '',
        description: '',
        category: 'other',
        priority: 'MEDIUM',
        ...initialValues,
      })
    }
  }, [initialValues, reset])

  const category = watch('category')
  const priority = watch('priority')
  const sessionId = watch('session_id')

  /**
   * `validateActivityCreation` is the single source of validation.
   *
   * Field-level react-hook-form rules are deliberately NOT used: RHF blocks its
   * own submit handler when a rule fails, so this validator would never run and
   * the user would see an invisible `aria-invalid` with no message explaining
   * what was wrong. One validator, one visible list of problems.
   */
  async function submit(values: ActivityFormValues) {
    const validation = validateActivityCreation(values)
    if (!validation.valid) {
      setValidationErrors(validation.errors)
      return
    }
    setValidationErrors([])
    await onSubmit(values)
  }

  const hasError = (field: string) =>
    validationErrors.some((message) => message.toLowerCase().startsWith(field))

  const backendMessage = error
    ? isApiError(error)
      ? error.message
      : `Failed to ${mode === 'create' ? 'create' : 'update'} the activity.`
    : null

  return (
    <form onSubmit={handleSubmit(submit)} noValidate>
      <Card>
        <CardHeader>
          <CardTitle>{mode === 'create' ? 'Activity details' : 'Edit activity'}</CardTitle>
        </CardHeader>

        <CardContent className="space-y-5">
          {/* Backend validation errors take precedence — they are authoritative. */}
          {backendMessage && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" aria-hidden="true" />
              <AlertDescription>{backendMessage}</AlertDescription>
            </Alert>
          )}

          {validationErrors.length > 0 && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" aria-hidden="true" />
              <AlertDescription>
                <ul className="list-disc space-y-1 pl-4">
                  {validationErrors.map((message) => (
                    <li key={message}>{message}</li>
                  ))}
                </ul>
              </AlertDescription>
            </Alert>
          )}

          {/* Session selector (optional) - only shown when sessions are provided */}
          {sessions && (
            <div className="space-y-1.5">
              <Label htmlFor="activity-session">Session (optional)</Label>
              <Select
                value={sessionId || ''}
                onValueChange={(value) => setValue('session_id', value || undefined)}
                disabled={sessionsLoading}
              >
                <SelectTrigger id="activity-session">
                  <SelectValue
                    placeholder={
                      sessionsLoading
                        ? 'Loading sessions…'
                        : sessions?.length
                          ? 'Link to a session (optional)…'
                          : 'No sessions available'
                    }
                  />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">None (no session link)</SelectItem>
                  {sessions?.map((session) => (
                    <SelectItem key={session.id} value={session.id}>
                      {session.title} ({new Date(session.start_time).toLocaleDateString()})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-xs text-muted-foreground">
                Link this activity to a session so volunteers can discover and choose it.
              </p>
            </div>
          )}

          <div className="space-y-1.5">
            <Label htmlFor="activity-title">Title</Label>
            <Input
              id="activity-title"
              {...register('title')}
              placeholder="e.g. Set up registration desk"
              aria-invalid={hasError('title')}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="activity-description">Description</Label>
            <Textarea
              id="activity-description"
              rows={4}
              {...register('description')}
              placeholder="What needs to be done?"
              aria-invalid={hasError('description')}
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="activity-category">Category</Label>
              <Select
                value={category}
                onValueChange={(value) => setValue('category', value as ActivityCategory)}
              >
                <SelectTrigger id="activity-category">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {CATEGORIES.map((value) => (
                    <SelectItem key={value} value={value}>
                      {getCategoryLabel(value)}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="activity-priority">Priority</Label>
              <Select
                value={priority}
                onValueChange={(value) => setValue('priority', value as ActivityPriority)}
              >
                <SelectTrigger id="activity-priority">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {PRIORITIES.map((value) => (
                    <SelectItem key={value} value={value}>
                      {getPriorityLabel(value)}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div className="space-y-1.5">
              <Label htmlFor="activity-start">Start date</Label>
              <Input id="activity-start" type="date" {...register('start_date')} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="activity-due">Due date</Label>
              <Input id="activity-due" type="date" {...register('due_date')} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="activity-hours">Estimated hours</Label>
              <Input
                id="activity-hours"
                type="number"
                min={0}
                step="0.5"
                {...register('estimated_hours', { valueAsNumber: true })}
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="activity-instructions">Instructions (optional)</Label>
            <Textarea
              id="activity-instructions"
              rows={3}
              {...register('instructions')}
              placeholder="Anything the volunteer needs to know before starting."
            />
          </div>

          <div className="flex flex-col gap-2 border-t pt-4 sm:flex-row-reverse">
            {/* Gated on isSubmitting, not just labelled — a double submit
                would create a duplicate activity or race two updates. */}
            <Button type="submit" disabled={isSubmitting} loading={isSubmitting} className="sm:flex-1">
              {isSubmitting
                ? mode === 'create'
                  ? 'Creating…'
                  : 'Saving…'
                : (submitLabel ?? (mode === 'create' ? 'Create activity' : 'Save changes'))}
            </Button>
            <Button
              type="button"
              variant="outline"
              onClick={onCancel}
              disabled={isSubmitting}
              className="sm:flex-1"
            >
              Cancel
            </Button>
          </div>
        </CardContent>
      </Card>
    </form>
  )
}
