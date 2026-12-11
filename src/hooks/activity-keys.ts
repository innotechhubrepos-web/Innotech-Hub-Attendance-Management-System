/**
 * Activity Query Keys — Issue #9
 *
 * Centralized query key factory for activity-related queries.
 * Exported for use in both query and mutation hooks.
 */

// ============================================================================
// QUERY KEY FACTORY (for cache management)
// ============================================================================

export const activityKeys = {
  all: ['activities'] as const,
  lists: () => [...activityKeys.all, 'list'] as const,
  list: (filters?: unknown) => [...activityKeys.lists(), filters] as const,
  details: () => [...activityKeys.all, 'detail'] as const,
  detail: (id: string) => [...activityKeys.details(), id] as const,
  assignments: () => [...activityKeys.all, 'assignments'] as const,
  assignment: (activityId: string) => [...activityKeys.assignments(), activityId] as const,
  progress: () => [...activityKeys.all, 'progress'] as const,
  progressDetail: (activityId: string) => [...activityKeys.progress(), activityId] as const,
  evidence: () => [...activityKeys.all, 'evidence'] as const,
  evidenceDetail: (activityId: string) => [...activityKeys.evidence(), activityId] as const,
  reviews: () => [...activityKeys.all, 'reviews'] as const,
  reviewsDetail: (activityId: string) => [...activityKeys.reviews(), activityId] as const,
  templates: ['activity-templates'] as const,
  templatesList: () => [...activityKeys.templates, 'list'] as const,
  templatesDetail: () => [...activityKeys.templates, 'detail'] as const,
  template: (id: string) => [...activityKeys.templatesDetail(), id] as const,
}

export const memberKeys = {
  all: ['member-assignments'] as const,
  lists: () => [...memberKeys.all, 'list'] as const,
  list: (userId: string, filters?: { status?: string[]; skip?: number; limit?: number }) =>
    [...memberKeys.lists(), userId, filters] as const,
  details: () => [...memberKeys.all, 'detail'] as const,
  detail: (assignmentId: string) => [...memberKeys.details(), assignmentId] as const,
  conflicts: () => [...memberKeys.all, 'conflicts'] as const,
  conflict: (activityId: string, userId: string) =>
    [...memberKeys.conflicts(), activityId, userId] as const,
}

export const templateKeys = {
  all: ['templates'] as const,
  lists: () => [...templateKeys.all, 'list'] as const,
  list: (filters?: { search?: string; category?: string[]; skip?: number; limit?: number }) =>
    [...templateKeys.lists(), filters] as const,
  details: () => [...templateKeys.all, 'detail'] as const,
  detail: (id: string) => [...templateKeys.details(), id] as const,
}

export const reportKeys = {
  all: ['reports'] as const,
  lists: () => [...reportKeys.all, 'list'] as const,
  list: (filters?: { type?: string[]; status?: string[]; skip?: number; limit?: number }) =>
    [...reportKeys.lists(), filters] as const,
  details: () => [...reportKeys.all, 'detail'] as const,
  detail: (id: string) => [...reportKeys.details(), id] as const,
  status: (id: string) => [...reportKeys.details(), id, 'status'] as const,
}
