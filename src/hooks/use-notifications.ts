import { useEffect, useRef } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { notificationService } from '@/services/notification-service'
import { useAuth } from '@/hooks/use-auth'
import { useToast } from '@/components/ui/toast'
import { getNotificationLink } from '@/lib/notification-utils'
import { isCriticalNotification } from '@/lib/notification-categories'
import type { ApiError } from '@/types/api'
import type { Notification, NotificationFilters } from '@/types/notification'

/** GET /notifications with optional server-side status/type filters. */
export function useNotifications(filters?: NotificationFilters) {
  return useQuery<Notification[]>({
    queryKey: ['notifications', 'list', filters ?? {}],
    queryFn: () => notificationService.list(filters),
  })
}

/** GET /notifications/{notificationId} — single-notification detail. */
export function useNotification(id: string | undefined, options?: { enabled?: boolean }) {
  return useQuery<Notification>({
    queryKey: ['notifications', 'detail', id ?? ''],
    queryFn: () => notificationService.get(id as string),
    enabled: !!id && (options?.enabled !== false),
  })
}

/** Polled unread list — powers the header bell badge and the toaster. */
export function useUnreadNotifications() {
  return useQuery<Notification[]>({
    queryKey: ['notifications', 'unread'],
    queryFn: () => notificationService.list({ status: 'UNREAD' }),
    refetchInterval: 60_000,
    // The bell must never surface an error UI; treat failures as "no unread".
    retry: false,
  })
}

/**
 * Drives the header bell count AND surfaces newly-arrived notifications as
 * toasts. "New" is detected by polling every 60s (the contract has no push
 * channel); the existing backlog on first load is not toasted. Returns the
 * current unread count.
 */
export function useNotificationToaster(): number {
  const { data } = useUnreadNotifications()
  const { user } = useAuth()
  const { toast } = useToast()
  const navigate = useNavigate()
  const seenIds = useRef<Set<string> | null>(null)

  useEffect(() => {
    if (data === undefined) return
    const ids = new Set(data.map((n) => n.id))

    // First successful load: remember the backlog without toasting it.
    if (seenIds.current === null) {
      seenIds.current = ids
      return
    }

    const fresh = data.filter((n) => !seenIds.current!.has(n.id))
    fresh.slice(0, 3).forEach((n) => {
      const link = getNotificationLink(n.type, user?.role)
      const critical = isCriticalNotification(n.type)
      toast({
        title: n.title,
        description: n.message,
        // Action-required notifications stay until dismissed and read as
        // urgent; routine ones fade after the default timeout.
        persistent: critical,
        variant: critical ? 'destructive' : 'default',
        onClick: link ? () => navigate(link) : undefined,
      })
    })
    seenIds.current = ids
  }, [data, toast, navigate, user?.role])

  return (data ?? []).length
}

/** PATCH /notifications/{id}/read */
export function useMarkNotificationRead() {
  const queryClient = useQueryClient()
  return useMutation<void, ApiError, string>({
    mutationFn: (id) => notificationService.markRead(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  })
}

/** PATCH /notifications/read-all */
export function useMarkAllNotificationsRead() {
  const queryClient = useQueryClient()
  return useMutation<void, ApiError, void>({
    mutationFn: () => notificationService.markAllRead(),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  })
}
