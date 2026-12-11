import { useNavigate } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { useCreateEvent } from '@/hooks/use-event-mutation'
import { EventForm } from '@/components/events/EventForm'
import { Button } from '@/components/ui/button'
import { PageHeader } from '@/pages/PageHeader'
import type { CreateEventFormValues } from '@/lib/validations/event'
import type { CreateEventRequest, EventBoundary } from '@/types/event'

/**
 * Create-session page. Transforms the form values (boundary as JSON text) into
 * the POST /sessions request body, then navigates back to the list on success.
 */
export function EventCreatePage() {
  const navigate = useNavigate()
  const createEventMutation = useCreateEvent()

  async function handleSubmit(values: CreateEventFormValues) {
    // Validated by the schema's superRefine, so this parse is safe.
    const boundary = JSON.parse(values.boundary) as EventBoundary
    const request: CreateEventRequest = {
      title: values.title,
      purpose: values.purpose || undefined,
      date: values.date,
      start_time: values.start_time,
      end_time: values.end_time,
      grace_period_minutes: values.grace_period_minutes,
      boundary_type: values.boundary_type,
      boundary,
      gps_update_interval: values.gps_update_interval,
      outside_grace_period: values.outside_grace_period,
      auto_timeout_minutes: values.auto_timeout_minutes,
    }

    try {
      await createEventMutation.mutateAsync(request)
      navigate('/admin/events')
    } catch {
      // Error surfaced by EventForm via the `error` prop.
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 border-b pb-4">
        <Button variant="ghost" size="sm" onClick={() => navigate('/admin/events')} className="gap-2">
          <ArrowLeft className="h-4 w-4" />
          Back
        </Button>
      </div>

      <PageHeader title="Create session" description="Set up a new attendance session." />

      <EventForm
        onSubmit={handleSubmit}
        isLoading={createEventMutation.isPending}
        error={createEventMutation.isError ? createEventMutation.error : null}
      />
    </div>
  )
}
