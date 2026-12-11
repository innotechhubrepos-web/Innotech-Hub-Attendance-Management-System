/**
 * Bulk Assignment Dialog — Phase 3 Milestone 13
 *
 * Admins select members and assign them to an activity. The backend is the
 * authority on conflicts: it returns which assignments it created and which it
 * refused (with a reason), and this dialog reports that result faithfully
 * rather than assuming success. On a partial failure the members that could not
 * be assigned stay selected so the admin can read the reason and retry, while
 * the ones that succeeded drop out.
 *
 * A single-member selection is the "individual assignment" path.
 */

import { useEffect, useMemo, useState } from 'react'
import { AlertCircle, AlertTriangle, Check, Loader2, Users, X } from 'lucide-react'
import { useAssignMultiple } from '@/hooks/use-activity-management'
import { isApiError } from '@/lib/api'
import type { Assignment } from '@/types/activity'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Input } from '@/components/ui/input'

interface BulkAssignmentDialogProps {
  activityId: string
  activityTitle: string
  existingAssignments: Assignment[] | undefined
  availableMembers: Array<{ id: string; name: string; email: string }>
  onClose: () => void
  onSuccess: () => void
}

interface BulkResult {
  created: Assignment[]
  failed: string[]
  errors: Array<{ user_id: string; reason: string }>
}

type Step = 'select' | 'confirm' | 'results'

export function BulkAssignmentDialog({
  activityId,
  activityTitle,
  existingAssignments = [],
  availableMembers,
  onClose,
  onSuccess,
}: BulkAssignmentDialogProps) {
  const [selectedMembers, setSelectedMembers] = useState<string[]>([])
  const [searchTerm, setSearchTerm] = useState('')
  const [step, setStep] = useState<Step>('select')
  const [result, setResult] = useState<BulkResult | null>(null)
  const assignMutation = useAssignMultiple(activityId)

  // Escape closes the dialog (unless a request is in flight).
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape' && !assignMutation.isPending) onClose()
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [onClose, assignMutation.isPending])

  const assignedMemberIds = useMemo(
    () => new Set(existingAssignments.map((a) => a.assigned_to_user_id)),
    [existingAssignments],
  )

  // Eligible = not already assigned, matching the search.
  const filteredMembers = useMemo(
    () =>
      availableMembers.filter(
        (member) =>
          !assignedMemberIds.has(member.id) &&
          (member.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
            member.email.toLowerCase().includes(searchTerm.toLowerCase())),
      ),
    [availableMembers, assignedMemberIds, searchTerm],
  )

  const memberById = useMemo(
    () => new Map(availableMembers.map((m) => [m.id, m])),
    [availableMembers],
  )
  const selectedMembersData = selectedMembers
    .map((id) => memberById.get(id))
    .filter((m): m is { id: string; name: string; email: string } => Boolean(m))

  function toggleMember(memberId: string) {
    setSelectedMembers((prev) =>
      prev.includes(memberId) ? prev.filter((id) => id !== memberId) : [...prev, memberId],
    )
  }

  function toggleSelectAll() {
    setSelectedMembers(
      selectedMembers.length === filteredMembers.length ? [] : filteredMembers.map((m) => m.id),
    )
  }

  async function handleAssign() {
    const res = (await assignMutation.mutateAsync({ user_ids: selectedMembers })) as BulkResult
    setResult(res)

    const failedIds = res.failed ?? res.errors?.map((e) => e.user_id) ?? []
    if (failedIds.length === 0) {
      // Everyone assigned — refresh the parent and close.
      onSuccess()
      return
    }

    // Partial failure: keep only the failed members selected so the admin can
    // read the reason and retry; the succeeded ones are already assigned.
    setSelectedMembers(failedIds)
    setStep('results')
  }

  const errorFor = (userId: string) =>
    result?.errors?.find((e) => e.user_id === userId)?.reason ?? 'Could not be assigned.'

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-foreground/40 p-4"
      onClick={() => !assignMutation.isPending && onClose()}
    >
      <Card
        role="dialog"
        aria-modal="true"
        aria-labelledby="bulk-assign-title"
        className="max-h-[90vh] w-full max-w-2xl overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        <CardHeader>
          <CardTitle id="bulk-assign-title" className="flex items-center gap-2">
            <Users className="h-5 w-5" aria-hidden="true" />
            Assign members to {activityTitle}
          </CardTitle>
        </CardHeader>

        <CardContent className="space-y-4">
          {/* A total failure (network / 500), distinct from per-member conflicts. */}
          {assignMutation.isError && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" aria-hidden="true" />
              <AlertDescription>
                {isApiError(assignMutation.error)
                  ? assignMutation.error.message
                  : 'The assignment request failed. Please try again.'}
              </AlertDescription>
            </Alert>
          )}

          {step === 'results' && result ? (
            <>
              <Alert variant={result.created.length > 0 ? 'default' : 'destructive'}>
                <AlertTriangle className="h-4 w-4" aria-hidden="true" />
                <AlertDescription>
                  {result.created.length > 0
                    ? `${result.created.length} assigned. ${selectedMembers.length} could not be assigned:`
                    : 'None could be assigned:'}
                </AlertDescription>
              </Alert>

              <ul className="space-y-1">
                {selectedMembersData.map((member) => (
                  <li
                    key={member.id}
                    className="flex items-start gap-2 rounded border border-destructive/30 bg-destructive/5 p-2 text-sm"
                  >
                    <X className="mt-0.5 h-4 w-4 shrink-0 text-destructive" aria-hidden="true" />
                    <span>
                      <span className="font-medium">{member.name}</span> — {errorFor(member.id)}
                    </span>
                  </li>
                ))}
              </ul>

              <p className="text-xs text-muted-foreground">
                The backend rejected these assignments. Resolve the conflict (for example, the
                member may already be assigned) and retry, or close.
              </p>

              <div className="flex justify-end gap-2">
                <Button variant="outline" onClick={onSuccess}>
                  Done
                </Button>
                <Button onClick={() => setStep('confirm')} disabled={selectedMembers.length === 0}>
                  Retry {selectedMembers.length}
                </Button>
              </div>
            </>
          ) : step === 'confirm' ? (
            <>
              <Alert>
                <AlertCircle className="h-4 w-4" aria-hidden="true" />
                <AlertDescription>
                  Assign {selectedMembers.length} member{selectedMembers.length !== 1 ? 's' : ''} to
                  this activity?
                </AlertDescription>
              </Alert>

              <div className="max-h-40 overflow-y-auto">
                <p className="mb-2 text-sm font-medium">Selected members:</p>
                <ul className="space-y-1">
                  {selectedMembersData.map((member) => (
                    <li
                      key={member.id}
                      className="flex items-center gap-2 rounded bg-muted p-2 text-sm"
                    >
                      <Check className="h-4 w-4 text-success" aria-hidden="true" />
                      <span>
                        {member.name} ({member.email})
                      </span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="flex justify-end gap-2">
                <Button
                  variant="outline"
                  onClick={() => setStep('select')}
                  disabled={assignMutation.isPending}
                >
                  Back
                </Button>
                <Button onClick={handleAssign} disabled={assignMutation.isPending} loading={assignMutation.isPending}>
                  {assignMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />}
                  Confirm assignment
                </Button>
              </div>
            </>
          ) : (
            <>
              {existingAssignments.length > 0 && (
                <Alert>
                  <AlertTriangle className="h-4 w-4" aria-hidden="true" />
                  <AlertDescription>
                    {existingAssignments.length} member{existingAssignments.length !== 1 ? 's' : ''}{' '}
                    already assigned. They are not shown below.
                  </AlertDescription>
                </Alert>
              )}

              <div className="space-y-1.5">
                <label htmlFor="member-search" className="block text-sm font-medium">
                  Search members
                </label>
                <Input
                  id="member-search"
                  type="search"
                  placeholder="Search by name or email…"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                />
              </div>

              <div>
                <div className="mb-2 flex items-center justify-between">
                  <p className="text-sm font-medium">Eligible members ({filteredMembers.length})</p>
                  {filteredMembers.length > 0 && (
                    <Button size="sm" variant="outline" onClick={toggleSelectAll}>
                      {selectedMembers.length === filteredMembers.length ? 'Deselect all' : 'Select all'}
                    </Button>
                  )}
                </div>

                <div className="max-h-64 overflow-y-auto rounded-lg border">
                  {filteredMembers.length === 0 ? (
                    <div className="p-4 text-center text-sm text-muted-foreground">
                      {availableMembers.length === assignedMemberIds.size
                        ? 'All members are already assigned.'
                        : 'No eligible members found.'}
                    </div>
                  ) : (
                    <div className="divide-y">
                      {filteredMembers.map((member) => (
                        <label
                          key={member.id}
                          className="flex cursor-pointer items-center gap-3 p-3 hover:bg-muted"
                        >
                          <input
                            type="checkbox"
                            checked={selectedMembers.includes(member.id)}
                            onChange={() => toggleMember(member.id)}
                            className="h-4 w-4"
                          />
                          <div className="flex-1">
                            <p className="text-sm font-medium">{member.name}</p>
                            <p className="text-xs text-muted-foreground">{member.email}</p>
                          </div>
                        </label>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              <div className="flex items-center justify-between pt-2">
                <p className="text-sm font-medium" role="status" aria-live="polite">
                  {selectedMembers.length} member{selectedMembers.length !== 1 ? 's' : ''} selected
                </p>
                <div className="flex gap-2">
                  <Button variant="outline" onClick={onClose}>
                    Cancel
                  </Button>
                  <Button onClick={() => setStep('confirm')} disabled={selectedMembers.length === 0}>
                    Next
                  </Button>
                </div>
              </div>
            </>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
