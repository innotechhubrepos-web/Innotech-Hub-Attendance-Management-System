import { AlertCircle, CheckCircle, Clock } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import {
  getPresenceStateLabel,
  getPresenceStateColor,
  getWarningLevelDisplay,
  formatPresenceDuration,
} from '@/lib/monitoring-utils'
import type { ParticipantPresence } from '@/types/monitoring'

interface ParticipantPresenceCardProps {
  presence: ParticipantPresence
  onAction?: (presence: ParticipantPresence) => void
  showAction?: boolean
  isLoading?: boolean
}

/**
 * Card component for displaying individual participant presence state.
 * Shows status, duration, warnings, and action buttons.
 */
export function ParticipantPresenceCard({
  presence,
  onAction,
  showAction = false,
  isLoading = false,
}: ParticipantPresenceCardProps) {
  const warningDisplay = getWarningLevelDisplay(presence.warning_level)
  const statusColor = getPresenceStateColor(presence.status)

  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardContent className="pt-4">
        <div className="space-y-3">
          {/* Header */}
          <div className="flex items-start justify-between gap-2">
            <div className="flex-1 min-w-0">
              <h4 className="font-medium truncate">{presence.user_name}</h4>
              <p className="text-xs text-muted-foreground">ID: {presence.user_id}</p>
            </div>
            <div className="flex items-center gap-1">
              {presence.is_verified && (
                <div title="Verified">
                  <CheckCircle className="h-4 w-4 text-green-600" />
                </div>
              )}
              {presence.warning_level !== 'none' && presence.warning_level && (
                <div title={warningDisplay.label}>
                  <AlertCircle className="h-4 w-4 text-yellow-600" />
                </div>
              )}
            </div>
          </div>

          {/* Status badge */}
          <Badge className={statusColor}>{getPresenceStateLabel(presence.status)}</Badge>

          {/* Details grid */}
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <p className="text-muted-foreground">Check-In</p>
              <p className="font-mono text-xs">{new Date(presence.check_in_time).toLocaleTimeString()}</p>
            </div>

            {presence.duration_seconds && (
              <div>
                <p className="text-muted-foreground">Duration</p>
                <p className="font-medium flex items-center gap-1">
                  <Clock className="h-3 w-3" />
                  {formatPresenceDuration(presence.duration_seconds)}
                </p>
              </div>
            )}

            {presence.last_location_time && (
              <div className="col-span-2">
                <p className="text-muted-foreground">Last Location Update</p>
                <p className="font-mono text-xs">{new Date(presence.last_location_time).toLocaleTimeString()}</p>
              </div>
            )}
          </div>

          {/* Warning status */}
          {presence.warning_level && presence.warning_level !== 'none' && (
            <div className={`p-2 rounded text-xs ${warningDisplay.color}`}>
              <p className="font-medium">{warningDisplay.label}</p>
              {presence.remark && <p className="mt-1">{presence.remark}</p>}
            </div>
          )}

          {/* Admin remark */}
          {presence.remark && (!presence.warning_level || presence.warning_level === 'none') && (
            <div className="p-2 rounded text-xs bg-blue-50 text-blue-800">
              <p className="font-medium">Remark</p>
              <p className="mt-1">{presence.remark}</p>
            </div>
          )}

          {/* Action button */}
          {showAction && onAction && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => onAction(presence)}
              disabled={isLoading}
              className="w-full"
            >
              Complete Attendance
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
