import { useState, type FormEvent } from 'react'
import { AlertCircle, CheckCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Textarea } from '@/components/ui/textarea'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useCreateTicket } from '@/hooks/use-tickets'
import { getTicketErrorMessage } from '@/lib/error-messages'
import { isApiError } from '@/lib/api'

interface EmergencyTicketFormProps {
  attendanceId: string
  onSuccess?: (ticketId: string) => void
}

const DESCRIPTION_MAX = 100

const EMERGENCY_REASONS = [
  'Medical Emergency',
  'Family Emergency',
  'Transportation Issue',
  'Personal Emergency',
  'Other',
] as const

/**
 * Member emergency-leave request — per API_contract.md → POST /tickets
 * ({ attendance_id, reason, description }). Description max 100 characters.
 */
export function EmergencyTicketForm({ attendanceId, onSuccess }: EmergencyTicketFormProps) {
  const [reason, setReason] = useState('')
  const [description, setDescription] = useState('')
  const mutation = useCreateTicket()

  function handleSubmit(e: FormEvent) {
    e.preventDefault()
    mutation.mutate(
      { attendance_id: attendanceId, reason: reason.trim(), description: description.trim() },
      { onSuccess: (res) => onSuccess?.(res.ticket_id) },
    )
  }

  if (mutation.isSuccess) {
    return (
      <Card className="border-green-200 bg-green-50">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-green-900">
            <CheckCircle className="h-5 w-5" aria-hidden="true" />
            Request submitted
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-green-800">
            Your emergency leave request has been submitted for administrator review.
          </p>
        </CardContent>
      </Card>
    )
  }

  const errorMessage = mutation.isError
    ? getTicketErrorMessage(isApiError(mutation.error) ? mutation.error.code : 'UNKNOWN')
    : null
  const canSubmit = reason.trim().length > 0 && description.trim().length > 0 && !mutation.isPending

  return (
    <Card>
      <CardHeader>
        <CardTitle>Request emergency leave</CardTitle>
        <CardDescription>Ask an administrator for permission to leave the event early.</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <div className="space-y-2">
            <label htmlFor="ticket-reason" className="text-sm font-medium">
              Reason *
            </label>
            <Select value={reason} onValueChange={setReason} disabled={mutation.isPending} required>
              <SelectTrigger id="ticket-reason">
                <SelectValue placeholder="Select a reason" />
              </SelectTrigger>
              <SelectContent>
                {EMERGENCY_REASONS.map((r) => (
                  <SelectItem key={r} value={r}>
                    {r}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <label htmlFor="ticket-description" className="text-sm font-medium">
              Details
            </label>
            <Textarea
              id="ticket-description"
              placeholder="Briefly explain (max 100 characters)…"
              rows={3}
              maxLength={DESCRIPTION_MAX}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              disabled={mutation.isPending}
            />
            <p className="text-right text-xs text-muted-foreground">
              {description.length}/{DESCRIPTION_MAX}
            </p>
          </div>

          {errorMessage && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" aria-hidden="true" />
              <AlertDescription>{errorMessage}</AlertDescription>
            </Alert>
          )}

          <Alert>
            <AlertCircle className="h-4 w-4" aria-hidden="true" />
            <AlertDescription className="text-xs">
              An administrator will review your request and you'll be notified of their decision.
            </AlertDescription>
          </Alert>

          <div className="flex justify-end">
            <Button type="submit" disabled={!canSubmit} loading={mutation.isPending}>
              {mutation.isPending ? 'Submitting…' : 'Submit request'}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
