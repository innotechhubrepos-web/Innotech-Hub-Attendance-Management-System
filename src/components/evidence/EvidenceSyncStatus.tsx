/**
 * Evidence Sync Status — Milestone 15 (offline → sync integration)
 *
 * Activates the offline/synchronization loop that already exists at the
 * unit level (offline-db, useSynchronization, connectivity) but was never
 * wired into a screen. For a given activity it:
 *  - reads the member's real pending (locally-stored) evidence,
 *  - shows the OfflinePendingIndicator with accurate counts + sync state,
 *  - automatically syncs when connectivity is restored,
 *  - offers a manual "Sync now" while online with pending work,
 *  - surfaces lost evidence (bytes gone) with a recapture action.
 *
 * The component renders nothing when there is nothing to report, so it is safe
 * to drop into any evidence-bearing screen.
 */

import { useRef } from 'react'
import { AlertCircle, RotateCcw } from 'lucide-react'
import { useOfflineState, useOnConnectivityChange } from '@/lib/connectivity'
import { usePendingEvidenceQuery } from '@/hooks/use-offline-state'
import { useSynchronization } from '@/hooks/use-synchronization'
import { OfflinePendingIndicator } from './OfflinePendingIndicator'
import { Button } from '@/components/ui/button'
import { Alert, AlertDescription } from '@/components/ui/alert'

interface EvidenceSyncStatusProps {
  assignmentId: string | undefined
  /** Invoked when the member chooses to re-capture lost evidence. */
  onRecapture?: () => void
  /** Extra classes applied only when the component actually renders. */
  className?: string
}

export function EvidenceSyncStatus({
  assignmentId,
  onRecapture,
  className,
}: EvidenceSyncStatusProps) {
  const isOffline = useOfflineState()
  const { data: pending = [] } = usePendingEvidenceQuery(assignmentId)
  const {
    mutate: sync,
    isPending: isSyncing,
    data: syncResult,
  } = useSynchronization(assignmentId)

  const pendingCount = pending.length
  const hasPending = pendingCount > 0
  const lostCount = syncResult?.lost_evidence_count ?? 0

  // Auto-sync the moment connectivity returns. The ref guards against firing
  // more than once per online session (and the isSyncing check prevents
  // overlapping runs) — "prevent duplicate synchronization".
  const hasTriggered = useRef(false)
  useOnConnectivityChange((isOnline) => {
    if (!isOnline) {
      hasTriggered.current = false
      return
    }
    if (assignmentId && !isSyncing && !hasTriggered.current) {
      hasTriggered.current = true
      sync()
    }
  })

  if (!assignmentId) return null
  // Nothing worth showing: online, nothing pending, not syncing, none lost.
  if (!isOffline && !hasPending && !isSyncing && lostCount === 0) return null

  return (
    <div className={`space-y-3 ${className ?? ''}`}>
      <OfflinePendingIndicator
        isOffline={isOffline}
        hasPending={hasPending}
        pendingCount={pendingCount}
        isSyncing={isSyncing}
      />

      {/* Manual trigger for the already-online-with-pending case (e.g. a
          reload after capturing offline). Auto-sync covers reconnects. */}
      {!isOffline && hasPending && !isSyncing && (
        <Button variant="outline" size="sm" onClick={() => sync()}>
          <RotateCcw className="mr-1 h-3 w-3" />
          Sync now
        </Button>
      )}

      {/* Lost evidence: bytes are gone and cannot be uploaded. Tell the member
          to capture it again — never fabricate or mark it as submitted. */}
      {lostCount > 0 && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription className="flex items-center justify-between gap-3">
            <span>
              {lostCount} evidence file{lostCount !== 1 ? 's' : ''} could no longer be
              found and must be captured again.
            </span>
            {onRecapture && (
              <Button
                variant="outline"
                size="sm"
                className="flex-shrink-0"
                onClick={onRecapture}
              >
                Capture again
              </Button>
            )}
          </AlertDescription>
        </Alert>
      )}
    </div>
  )
}
