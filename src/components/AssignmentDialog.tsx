/**
 * Assignment Dialog — Stage 5 D4
 *
 * Admins assign members to an activity. Handles conflict detection and displays
 * user-friendly error messages when members already have active assignments.
 *
 * Features:
 * - Server-side pagination and search
 * - Persistent selection across pages
 * - 409 conflict detection and retry capability
 *
 * On conflict (409), extracts member_ids from error response and displays
 * which members cannot be assigned and why.
 */

import { useEffect, useState } from 'react'
import { AlertCircle, Loader2, Users, X, ChevronLeft, ChevronRight, Search } from 'lucide-react'
import { useAssignVolunteer } from '@/hooks/use-activity-management'
import { useAssignmentMembers } from '@/hooks/use-assignment-members'
import { isApiError } from '@/lib/api'
import type { AxiosError } from 'axios'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Input } from '@/components/ui/input'
import { logger } from '@/lib/logger'

interface AssignmentDialogProps {
  activityId: string
  activityTitle: string
  open: boolean
  onOpenChange: (open: boolean) => void
}

interface ConflictError {
  code: string
  message: string
  member_ids?: string[]
}

const MEMBERS_PER_PAGE = 20

export function AssignmentDialog({
  activityId,
  activityTitle,
  open,
  onOpenChange,
}: AssignmentDialogProps) {
  const [selectedMembers, setSelectedMembers] = useState<Set<string>>(new Set())
  const [searchTerm, setSearchTerm] = useState('')
  const [currentPage, setCurrentPage] = useState(1)
  const [conflictMembers, setConflictMembers] = useState<Map<string, string>>(new Map())
  
  const assignMutation = useAssignVolunteer(activityId)
  
  // Fetch members for current page with search
  const { data: memberData, isLoading: isLoadingMembers, error: memberLoadError } = useAssignmentMembers(
    activityId,
    currentPage,
    MEMBERS_PER_PAGE,
    searchTerm
  )

  const memberOptions = memberData?.items || []
  const pagination = memberData?.pagination
  const totalPages = pagination?.total_pages || 1

  // Reset page when search changes
  useEffect(() => {
    setCurrentPage(1)
  }, [searchTerm])

  // Escape closes the dialog (unless a request is in flight).
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape' && !assignMutation.isPending) {
        onOpenChange(false)
      }
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [onOpenChange, assignMutation.isPending])

  // Clear conflicts when dialog opens, but preserve selections
  useEffect(() => {
    if (open) {
      setConflictMembers(new Map())
      setSearchTerm('')
      setCurrentPage(1)
    }
  }, [open])

  const handleSelectMember = (memberId: string) => {
    setSelectedMembers((prev) => {
      const updated = new Set(prev)
      if (updated.has(memberId)) {
        updated.delete(memberId)
      } else {
        updated.add(memberId)
      }
      return updated
    })
    
    // Clear any existing conflict for this member if they're being re-selected
    if (conflictMembers.has(memberId)) {
      setConflictMembers((prev) => {
        const updated = new Map(prev)
        updated.delete(memberId)
        return updated
      })
    }
  }

  const handleAssign = async () => {
    if (selectedMembers.size === 0) return

    try {
      await assignMutation.mutateAsync({
        memberIds: Array.from(selectedMembers),
      })
      setSelectedMembers(new Set())
      onOpenChange(false)
    } catch (error) {
      // Extract conflict details from error response
      if (isApiError(error)) {
        const axiosError = error as AxiosError<{ detail?: ConflictError }>
        if (axiosError.response?.status === 409 && axiosError.response?.data?.detail) {
          const detail = axiosError.response.data.detail
          if (detail.member_ids && Array.isArray(detail.member_ids)) {
            // Map member IDs to member names for display
            const conflicts = new Map<string, string>()
            detail.member_ids.forEach((memberId: string) => {
              const member = memberOptions.find((m) => m.id === memberId)
              // Build display string with available fields
              let displayStr = ''
              if (member?.full_name && member?.email) {
                displayStr = `${member.full_name} (${member.email})`
              } else if (member?.full_name) {
                displayStr = member.full_name
              } else if (member?.email) {
                displayStr = member.email
              } else {
                displayStr = `Member ${memberId}`
              }
              conflicts.set(memberId, displayStr)
            })
            setConflictMembers(conflicts)
            // Remove conflicted members from selection so admin can retry with different ones
            setSelectedMembers((prev) => {
              const updated = new Set(prev)
              conflicts.forEach((_, memberId) => updated.delete(memberId))
              return updated
            })
          }
        }
      }
      logger.error('Failed to assign members:', error)
    }
  }

  const selectedMemberCount = selectedMembers.size
  const hasConflicts = conflictMembers.size > 0
  const canAssign = selectedMemberCount > 0 && !assignMutation.isPending && !isLoadingMembers

  return open ? (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <Card className="w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Users className="h-5 w-5" />
              <div>
                <CardTitle>Assign Members</CardTitle>
                <p className="text-sm text-gray-600 mt-1">Assign members to &quot;{activityTitle}&quot;</p>
              </div>
            </div>
            <button
              onClick={() => onOpenChange(false)}
              disabled={assignMutation.isPending}
              className="text-gray-400 hover:text-gray-600"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </CardHeader>

        <CardContent className="space-y-4">
          {/* Loading State */}
          {isLoadingMembers && (
            <Alert>
              <Loader2 className="h-4 w-4 animate-spin" />
              <AlertDescription>Loading members...</AlertDescription>
            </Alert>
          )}

          {/* Member Loading Error */}
          {memberLoadError && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                Failed to load members. Please close and try again.
              </AlertDescription>
            </Alert>
          )}

          {/* Conflict Alert */}
          {hasConflicts && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                <p className="font-semibold mb-2">Cannot assign — active assignments exist:</p>
                <ul className="list-disc list-inside text-sm space-y-1">
                  {Array.from(conflictMembers.values()).map((name) => (
                    <li key={name}>{name}</li>
                  ))}
                </ul>
                <p className="mt-2 text-xs text-gray-600">
                  Select different members or wait until these members complete their current assignments.
                </p>
              </AlertDescription>
            </Alert>
          )}

          {/* Search Input */}
          {memberOptions.length > 0 && (
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <Input
                placeholder="Search by name or email..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                disabled={assignMutation.isPending}
                className="pl-10"
              />
            </div>
          )}

          {/* Unavailable State: No Members and Not Loading */}
          {memberOptions.length === 0 && !isLoadingMembers && !memberLoadError && (
            <Alert>
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                <p className="font-semibold mb-2">No members found</p>
                <p className="text-sm">
                  {searchTerm ? 'Try adjusting your search terms.' : 'No members available to assign.'}
                </p>
              </AlertDescription>
            </Alert>
          )}

          {/* Member List */}
          {memberOptions.length > 0 && (
            <div className="border rounded-md p-3 space-y-2 max-h-64 overflow-y-auto">
              {memberOptions.map((member) => {
                const isSelected = selectedMembers.has(member.id)
                const hasConflict = conflictMembers.has(member.id)
                return (
                  <label
                    key={member.id}
                    className={`flex items-center gap-3 p-2 rounded cursor-pointer hover:bg-gray-100 ${
                      hasConflict ? 'opacity-50' : ''
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={isSelected}
                      onChange={() => handleSelectMember(member.id)}
                      disabled={assignMutation.isPending || hasConflict}
                      className="w-4 h-4 rounded"
                    />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">
                        {member.full_name || `Member ${member.id}`}
                      </p>
                      <p className="text-xs text-gray-500 truncate">
                        {member.email || '(no email)'}
                      </p>
                    </div>
                    {hasConflict && <X className="h-4 w-4 text-red-500 flex-shrink-0" />}
                  </label>
                )
              })}
            </div>
          )}

          {/* Pagination Controls */}
          {memberOptions.length > 0 && totalPages > 1 && (
            <div className="flex items-center justify-between pt-2 pb-2 border-t">
              <div className="text-sm text-gray-600">
                Page {currentPage} of {totalPages} {searchTerm ? `(filtered)` : ''}
              </div>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                  disabled={currentPage === 1 || assignMutation.isPending}
                  className="gap-1"
                >
                  <ChevronLeft className="h-4 w-4" />
                  Previous
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                  disabled={currentPage === totalPages || assignMutation.isPending}
                  className="gap-1"
                >
                  Next
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </div>
            </div>
          )}

          {/* Selected Members Summary */}
          {selectedMemberCount > 0 && (
            <div className="bg-blue-50 border border-blue-200 rounded-md p-3">
              <p className="text-sm font-medium text-blue-900">
                {selectedMemberCount} member{selectedMemberCount !== 1 ? 's' : ''} selected
              </p>
            </div>
          )}

          {/* Error Display */}
          {assignMutation.isError && !hasConflicts && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                {isApiError(assignMutation.error)
                  ? assignMutation.error.message
                  : 'Failed to assign members. Please try again.'}
              </AlertDescription>
            </Alert>
          )}

          {/* Action Buttons */}
          <div className="flex gap-2 justify-end pt-4">
            <Button
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={assignMutation.isPending}
            >
              Cancel
            </Button>
            <Button
              onClick={handleAssign}
              disabled={!canAssign}
              className="gap-2"
            >
              {assignMutation.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
              Assign {selectedMemberCount > 0 ? `(${selectedMemberCount})` : ''}
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  ) : null
}
