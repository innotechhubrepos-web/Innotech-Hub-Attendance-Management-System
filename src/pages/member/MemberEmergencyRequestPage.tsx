/**
 * Member Emergency Leave Request Page
 * 
 * Allows members to request emergency leave during an active session.
 * Per API Contract: POST /tickets
 */

import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { AlertCircle, ArrowLeft, Loader2 } from 'lucide-react'
import { useCreateTicket } from '@/hooks/use-tickets'
import { PageHeader } from '@/pages/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'

const EMERGENCY_REASONS = [
  'Medical Emergency',
  'Family Emergency',
  'Transportation Issue',
  'Personal Emergency',
  'Other',
] as const

export function MemberEmergencyRequestPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const attendanceId = searchParams.get('attendance_id')
  const sessionTitle = searchParams.get('session_title')

  const [reason, setReason] = useState('')
  const [description, setDescription] = useState('')

  const createTicket = useCreateTicket()

  if (!attendanceId) {
    return (
      <div className="space-y-4">
        <PageHeader
          title="Emergency Leave Request"
          description="Request emergency leave for an active session"
        />
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription>
            Missing attendance information. Please try again from the session page.
          </AlertDescription>
        </Alert>
        <Button variant="outline" onClick={() => navigate('/member/events')}>
          <ArrowLeft className="mr-2 h-4 w-4" aria-hidden="true" />
          Back to Sessions
        </Button>
      </div>
    )
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()

    if (!attendanceId || !reason || !description.trim()) {
      return
    }

    try {
      await createTicket.mutateAsync({
        attendance_id: attendanceId,
        reason,
        description: description.trim(),
      })

      // Success - navigate back to attendance history
      navigate('/member/attendance', {
        state: {
          message: 'Emergency leave request submitted successfully. An admin will review it shortly.',
        },
      })
    } catch (error) {
      // Error is handled by the mutation hook and displayed in the UI
    }
  }

  const canSubmit = reason && description.trim().length > 0 && !createTicket.isPending

  return (
    <div className="space-y-6">
      <div>
        <Button
          variant="ghost"
          onClick={() => navigate('/member/events')}
          className="mb-4"
        >
          <ArrowLeft className="h-4 w-4 mr-2" aria-hidden="true" />
          Back to Sessions
        </Button>

        <PageHeader
          title="Emergency Leave Request"
          description={
            sessionTitle
              ? `Request emergency leave for: ${sessionTitle}`
              : 'Request emergency leave for the current session'
          }
        />
      </div>

      {createTicket.isError && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription>
            Failed to submit request. Please try again or contact an administrator.
          </AlertDescription>
        </Alert>
      )}

      <form onSubmit={handleSubmit}>
        <Card>
          <CardHeader>
            <CardTitle>Request Details</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <Alert>
              <AlertCircle className="h-4 w-4" aria-hidden="true" />
              <AlertDescription>
                This request will be reviewed by an administrator. You will be notified
                when it is approved or rejected.
              </AlertDescription>
            </Alert>

            <div className="space-y-2">
              <Label htmlFor="reason">Reason *</Label>
              <Select value={reason} onValueChange={setReason} required>
                <SelectTrigger id="reason">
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
              <Label htmlFor="description">Description *</Label>
              <Textarea
                id="description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Please provide details about your emergency situation..."
                rows={4}
                maxLength={1000}
                required
              />
              <p className="text-xs text-muted-foreground">
                {description.length}/1000 characters
              </p>
            </div>

            <div className="flex gap-3 pt-4 border-t">
              <Button
                type="submit"
                disabled={!canSubmit}
                className="bg-orange-600 hover:bg-orange-700"
              >
                {createTicket.isPending && (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
                )}
                Submit Request
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => navigate('/member/events')}
                disabled={createTicket.isPending}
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
