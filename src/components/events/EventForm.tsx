import { useEffect, useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { AlertCircle } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { createEventSchema, type CreateEventFormValues } from '@/lib/validations/event'
import { getAuthErrorMessage } from '@/lib/error-messages'
import type { ApiError } from '@/types/api'
import { BoundaryCapture } from './BoundaryCapture'

interface EventFormProps {
  onSubmit: (values: CreateEventFormValues) => Promise<void>
  isLoading?: boolean
  error?: ApiError | null
}

/** 
 * Convert a stored ISO string (UTC) to the value a datetime-local input expects (local time).
 * datetime-local expects format: "YYYY-MM-DDTHH:mm" in local timezone
 */
function toLocalInput(iso: string): string {
  if (!iso) return ''
  
  // Parse the UTC ISO string
  const date = new Date(iso)
  
  // Get local date components
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  
  // Return in datetime-local format
  return `${year}-${month}-${day}T${hours}:${minutes}`
}

/**
 * Create-session form. Matches POST /sessions in API_contract.md (GeoJSON /
 * captured-points boundary, monitoring timing fields). The contract has no
 * update endpoint, so this form is create-only.
 */
export function EventForm({ onSubmit, isLoading = false, error }: EventFormProps) {
  const form = useForm<CreateEventFormValues>({
    resolver: zodResolver(createEventSchema),
    defaultValues: {
      title: '',
      purpose: '',
      date: '',
      start_time: '',
      end_time: '',
      grace_period_minutes: 10,
      boundary_type: 'GEOJSON',
      boundary: '',
      gps_update_interval: 15,
      outside_grace_period: 10,
      auto_timeout_minutes: 30,
    },
  })

  async function handleSubmit(values: CreateEventFormValues) {
    await onSubmit(values)
  }

  const boundaryType = form.watch('boundary_type')
  const [confirmRawPoints, setConfirmRawPoints] = useState(false)

  // reset confirmation when boundary type changes
  useEffect(() => {
    setConfirmRawPoints(false)
  }, [boundaryType])

  const errorMessage = error ? getAuthErrorMessage(error) : null

  return (
    <div className="space-y-6">
      {errorMessage && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription>{errorMessage}</AlertDescription>
        </Alert>
      )}

      <Form {...form}>
        <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-6" noValidate>
          {/* Basic information */}
          <Card>
            <CardHeader>
              <CardTitle>Basic information</CardTitle>
              <CardDescription>Title, purpose, and date</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <FormField
                control={form.control}
                name="title"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Title</FormLabel>
                    <FormControl>
                      <Input placeholder="e.g., Workshop Attendance" disabled={isLoading} {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="purpose"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Purpose (optional)</FormLabel>
                    <FormControl>
                      <Textarea
                        placeholder="What is this session for?"
                        rows={3}
                        disabled={isLoading}
                        {...field}
                        value={field.value ?? ''}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="date"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Date</FormLabel>
                    <FormControl>
                      <Input type="date" disabled={isLoading} {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </CardContent>
          </Card>

          {/* Schedule */}
          <Card>
            <CardHeader>
              <CardTitle>Schedule</CardTitle>
              <CardDescription>Start/end window and late grace period</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <FormField
                  control={form.control}
                  name="start_time"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Start time</FormLabel>
                      <FormControl>
                        <Input
                          type="datetime-local"
                          disabled={isLoading}
                          name={field.name}
                          ref={field.ref}
                          onBlur={field.onBlur}
                          value={toLocalInput(field.value)}
                          onChange={(e) => {
                            // datetime-local gives "YYYY-MM-DDTHH:mm" in LOCAL timezone
                            // We need to convert this to UTC for the backend
                            if (e.target.value) {
                              // Parse as local time and convert to UTC ISO string
                              const localDate = new Date(e.target.value)
                              field.onChange(localDate.toISOString())
                            } else {
                              field.onChange('')
                            }
                          }}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="end_time"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>End time</FormLabel>
                      <FormControl>
                        <Input
                          type="datetime-local"
                          disabled={isLoading}
                          name={field.name}
                          ref={field.ref}
                          onBlur={field.onBlur}
                          value={toLocalInput(field.value)}
                          onChange={(e) => {
                            // datetime-local gives "YYYY-MM-DDTHH:mm" in LOCAL timezone
                            // We need to convert this to UTC for the backend
                            if (e.target.value) {
                              // Parse as local time and convert to UTC ISO string
                              const localDate = new Date(e.target.value)
                              field.onChange(localDate.toISOString())
                            } else {
                              field.onChange('')
                            }
                          }}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <FormField
                control={form.control}
                name="grace_period_minutes"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Grace period (minutes)</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        min={0}
                        step={1}
                        disabled={isLoading}
                        name={field.name}
                        ref={field.ref}
                        onBlur={field.onBlur}
                        value={field.value ?? ''}
                        onChange={(e) =>
                          field.onChange(e.target.value === '' ? undefined : Number(e.target.value))
                        }
                      />
                    </FormControl>
                    <FormDescription>
                      Check-ins after start time + grace are marked <em>late</em>.
                    </FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </CardContent>
          </Card>

          {/* Boundary */}
          <Card>
            <CardHeader>
              <CardTitle>Venue Boundary</CardTitle>
              <CardDescription>Define the geographic area using corner points</CardDescription>
            </CardHeader>
            <CardContent>
                <FormField
                  control={form.control}
                  name="boundary_type"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Boundary type</FormLabel>
                      <FormControl>
                        <Select onValueChange={field.onChange} value={field.value}>
                          <SelectTrigger>
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="GEOJSON">GeoJSON Polygon</SelectItem>
                            <SelectItem value="CAPTURED_POINTS">Captured points (raw)</SelectItem>
                          </SelectContent>
                        </Select>
                      </FormControl>
                      <FormDescription>Choose how the boundary will be sent to the server.</FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              <FormField
                control={form.control}
                name="boundary"
                render={({ field }) => (
                  <FormItem>
                    <FormControl>
                        <BoundaryCapture
                          initialBoundary={field.value}
                          onChange={field.onChange}
                          disabled={isLoading}
                          boundaryType={boundaryType}
                        />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </CardContent>
          </Card>

          {/* Monitoring */}
          <Card>
            <CardHeader>
              <CardTitle>Monitoring settings</CardTitle>
              <CardDescription>Presence-tracking timing (seconds / minutes)</CardDescription>
            </CardHeader>
            <CardContent className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <FormField
                control={form.control}
                name="gps_update_interval"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>GPS update interval (s)</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        min={1}
                        step={1}
                        disabled={isLoading}
                        name={field.name}
                        ref={field.ref}
                        onBlur={field.onBlur}
                        value={field.value ?? ''}
                        onChange={(e) =>
                          field.onChange(e.target.value === '' ? undefined : Number(e.target.value))
                        }
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="outside_grace_period"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Outside grace (s)</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        min={0}
                        step={1}
                        disabled={isLoading}
                        name={field.name}
                        ref={field.ref}
                        onBlur={field.onBlur}
                        value={field.value ?? ''}
                        onChange={(e) =>
                          field.onChange(e.target.value === '' ? undefined : Number(e.target.value))
                        }
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="auto_timeout_minutes"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Auto timeout (min)</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        min={1}
                        step={1}
                        disabled={isLoading}
                        name={field.name}
                        ref={field.ref}
                        onBlur={field.onBlur}
                        value={field.value ?? ''}
                        onChange={(e) =>
                          field.onChange(e.target.value === '' ? undefined : Number(e.target.value))
                        }
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </CardContent>
          </Card>

          <div className="flex justify-end gap-4">
            <div className="flex items-center gap-3 mr-auto">
              {boundaryType === 'CAPTURED_POINTS' && (
                <div className="flex items-center gap-2">
                  <Checkbox checked={confirmRawPoints} onCheckedChange={(v) => setConfirmRawPoints(Boolean(v))} />
                  <Label>I confirm sending raw captured points to the server</Label>
                </div>
              )}
            </div>

            <Button type="submit" disabled={isLoading || (boundaryType === 'CAPTURED_POINTS' && !confirmRawPoints)} loading={isLoading}>
              {isLoading ? 'Creating…' : 'Create session'}
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}
