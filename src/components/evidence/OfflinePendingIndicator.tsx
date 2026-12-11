/**
 * Offline Pending Indicator — Milestone 15 Phase 5
 *
 * Shows status of offline mode and pending synchronization.
 * Displays:
 * - Offline badge
 * - Pending count
 * - Sync in progress spinner
 * - Clear messaging
 */

import { AlertCircle, Loader2, Wifi, WifiOff } from 'lucide-react'
import { Card } from '@/components/ui/card'

interface OfflinePendingIndicatorProps {
  isOffline: boolean
  hasPending: boolean
  pendingCount?: number
  isSyncing?: boolean
}

export function OfflinePendingIndicator({
  isOffline,
  hasPending,
  pendingCount,
  isSyncing = false,
}: OfflinePendingIndicatorProps) {
  // Nothing to show if online and no pending
  if (!isOffline && !hasPending) {
    return null
  }

  return (
    <Card className="border-l-4 border-l-amber-500 bg-amber-50">
      <div className="p-4">
        <div className="flex items-center gap-3">
          {/* Status icon */}
          {isSyncing && <Loader2 className="w-5 h-5 text-blue-600 animate-spin flex-shrink-0" />}
          {isOffline && !isSyncing && (
            <WifiOff className="w-5 h-5 text-amber-600 flex-shrink-0" />
          )}
          {!isOffline && hasPending && !isSyncing && (
            <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0" />
          )}

          {/* Content */}
          <div className="flex-1 min-w-0">
            {isSyncing && (
              <>
                <p className="text-sm font-medium text-gray-900">
                  Syncing {pendingCount ? `(${pendingCount} items)` : ''}...
                </p>
                <p className="text-xs text-gray-600 mt-1">
                  Your data is being synchronized with the server
                </p>
              </>
            )}

            {isOffline && !isSyncing && (
              <>
                <p className="text-sm font-medium text-gray-900">You are offline</p>
                {hasPending && (
                  <p className="text-xs text-gray-600 mt-1">
                    {pendingCount ? (
                      <>
                        {pendingCount} item{pendingCount !== 1 ? 's' : ''} pending • Will sync
                        when back online
                      </>
                    ) : (
                      'Pending items will sync when you are back online'
                    )}
                  </p>
                )}
                {!hasPending && (
                  <p className="text-xs text-gray-600 mt-1">
                    You can continue working • Changes will sync when connected
                  </p>
                )}
              </>
            )}

            {!isOffline && hasPending && !isSyncing && (
              <>
                <p className="text-sm font-medium text-gray-900">
                  {pendingCount ? `${pendingCount} item` : 'Items'} pending sync
                </p>
                <p className="text-xs text-gray-600 mt-1">
                  Your connection is restored • Syncing will begin shortly
                </p>
              </>
            )}
          </div>

          {/* Online indicator */}
          {!isOffline && (
            <Wifi className="w-5 h-5 text-green-600 flex-shrink-0" />
          )}
        </div>
      </div>
    </Card>
  )
}
