import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertCircle, Bell, Check, CheckCheck, ChevronRight, Search } from 'lucide-react'
import { useAuth } from '@/hooks/use-auth'
import {
  useMarkAllNotificationsRead,
  useMarkNotificationRead,
  useNotifications,
} from '@/hooks/use-notifications'
import { useToast } from '@/components/ui/toast'
import { PageHeader } from '@/pages/PageHeader'
import { FullPageSpinner } from '@/components/common/FullPageSpinner'
import { Card, CardContent } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  formatNotificationTime,
  getNotificationDateGroup,
  getNotificationLink,
  getNotificationMeta,
  getNotificationStatusColor,
} from '@/lib/notification-utils'
import {
  getNotificationCategory,
  getNotificationCategoryLabel,
  NOTIFICATION_CATEGORIES,
  type NotificationCategory,
} from '@/lib/notification-categories'
import type { Notification, NotificationStatus } from '@/types/notification'

type StatusFilter = 'all' | 'UNREAD' | 'READ'
type CategoryFilter = 'all' | NotificationCategory
type GroupMode = 'date' | 'category'

const STATUS_FILTERS: { label: string; value: StatusFilter }[] = [
  { label: 'All', value: 'all' },
  { label: 'Unread', value: 'UNREAD' },
  { label: 'Read', value: 'READ' },
]

const DATE_GROUP_ORDER = ['Today', 'Yesterday', 'Earlier'] as const
const CATEGORY_GROUP_ORDER = NOTIFICATION_CATEGORIES.map((c) => c.value)

const selectClass =
  'flex h-9 rounded-md border border-input bg-background px-3 py-1 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2'

/**
 * Notification Center — per API_contract.md → Notifications.
 * Server-side filters: status + type. Search + grouping are client-side (the
 * contract exposes neither). Clicking a notification marks it read and navigates
 * to a page relevant to its type (see getNotificationLink caveat).
 */
export function NotificationsPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const { toast } = useToast()

  const [status, setStatus] = useState<StatusFilter>('all')
  const [category, setCategory] = useState<CategoryFilter>('all')
  const [search, setSearch] = useState('')
  const [groupMode, setGroupMode] = useState<GroupMode>('date')

  // Only status is a server-side filter — the contract's `type=` filter matches
  // a single raw type, which cannot express a category that spans several. So
  // category is applied client-side against the status-filtered list.
  const query = useNotifications({
    status: status === 'all' ? undefined : (status as NotificationStatus),
  })
  const markRead = useMarkNotificationRead()
  const markAll = useMarkAllNotificationsRead()

  // Filter (category + client search) → sort (newest first) → group.
  const { list, byGroup, groupOrder } = useMemo(() => {
    const q = search.trim().toLowerCase()
    const filtered = (query.data ?? [])
      .filter((n) => category === 'all' || getNotificationCategory(n.type) === category)
      .filter((n) => !q || n.title.toLowerCase().includes(q) || n.message.toLowerCase().includes(q))
      .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())

    const buckets: Record<string, Notification[]> = {}
    if (groupMode === 'date') {
      for (const label of DATE_GROUP_ORDER) buckets[label] = []
      for (const n of filtered) buckets[getNotificationDateGroup(n.created_at)].push(n)
      return { list: filtered, byGroup: buckets, groupOrder: DATE_GROUP_ORDER as readonly string[] }
    }

    // Group by category, in the canonical category order.
    for (const n of filtered) {
      const key = getNotificationCategoryLabel(getNotificationCategory(n.type))
      ;(buckets[key] ??= []).push(n)
    }
    const order = CATEGORY_GROUP_ORDER.map(getNotificationCategoryLabel)
    return { list: filtered, byGroup: buckets, groupOrder: order }
  }, [query.data, search, category, groupMode])

  const unreadCount = (query.data ?? []).filter((n) => n.status === 'UNREAD').length
  const isFiltered = search.trim() !== '' || status !== 'all' || category !== 'all'

  function handleMarkAll() {
    markAll.mutate(undefined, {
      onSuccess: () => toast({ title: 'All notifications marked as read.', variant: 'success' }),
      onError: () =>
        toast({ title: "Couldn't mark all as read.", description: 'Please try again.', variant: 'destructive' }),
    })
  }

  function handleOpen(n: Notification) {
    if (n.status === 'UNREAD') markRead.mutate(n.id)
    navigate(getNotificationLink(n.type, user?.role))
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Notifications"
        description="System alerts about your attendance, events, and requests."
      />

      {/* Filters + mark-all */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          {STATUS_FILTERS.map((f) => (
            <Button
              key={f.value}
              variant={status === f.value ? 'default' : 'outline'}
              size="sm"
              onClick={() => setStatus(f.value)}
            >
              {f.label}
            </Button>
          ))}
          <select
            className={selectClass}
            value={category}
            onChange={(e) => setCategory(e.target.value as CategoryFilter)}
            aria-label="Filter by category"
          >
            <option value="all">All categories</option>
            {NOTIFICATION_CATEGORIES.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </select>

          <select
            className={selectClass}
            value={groupMode}
            onChange={(e) => setGroupMode(e.target.value as GroupMode)}
            aria-label="Group notifications by"
          >
            <option value="date">Group by date</option>
            <option value="category">Group by category</option>
          </select>
        </div>

        <Button
          variant="outline"
          size="sm"
          onClick={handleMarkAll}
          disabled={unreadCount === 0 || markAll.isPending}
        >
          <CheckCheck className="mr-2 h-4 w-4" aria-hidden="true" />
          Mark all read
        </Button>
      </div>

      {/* Search */}
      <div className="relative">
        <Search
          className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground"
          aria-hidden="true"
        />
        <Input
          className="pl-9"
          placeholder="Search notifications…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {/* List */}
      {query.isLoading ? (
        <FullPageSpinner label="Loading notifications…" />
      ) : query.isError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertDescription>Failed to load notifications. Please try again.</AlertDescription>
        </Alert>
      ) : list.length === 0 ? (
        <div className="rounded-lg border border-dashed p-12 text-center">
          <Bell className="mx-auto mb-3 h-8 w-8 text-muted-foreground" aria-hidden="true" />
          <p className="text-sm text-muted-foreground">
            {isFiltered ? 'No notifications match your filters.' : "You're all caught up — no notifications."}
          </p>
        </div>
      ) : (
        <div className="space-y-6">
          {groupOrder
            .filter((groupName) => (byGroup[groupName]?.length ?? 0) > 0)
            .map((groupName) => (
            <section key={groupName} className="space-y-2">
              <h2 className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                {groupName}
              </h2>
              <ul className="space-y-2">
                {byGroup[groupName].map((n) => {
                  const meta = getNotificationMeta(n.type)
                  const Icon = meta.icon
                  const unread = n.status === 'UNREAD'
                  return (
                    <li key={n.id}>
                      <Card
                        role="button"
                        tabIndex={0}
                        onClick={() => handleOpen(n)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter' || e.key === ' ') {
                            e.preventDefault()
                            handleOpen(n)
                          }
                        }}
                        className={
                          unread
                            ? 'cursor-pointer border-primary/30 bg-primary/5 transition-shadow hover:shadow-md'
                            : 'cursor-pointer transition-shadow hover:shadow-md'
                        }
                      >
                        <CardContent className="flex items-start gap-3 py-4">
                          <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
                            <Icon className="h-4 w-4" aria-hidden="true" />
                          </span>
                          <div className="min-w-0 flex-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <p className="font-medium">{n.title}</p>
                              <Badge variant="secondary" className="text-xs">
                                {meta.label}
                              </Badge>
                              <Badge className={getNotificationStatusColor(n.status)}>
                                {n.status.toLowerCase()}
                              </Badge>
                            </div>
                            <p className="mt-1 text-sm text-muted-foreground">{n.message}</p>
                            <p className="mt-1 text-xs text-muted-foreground">
                              {formatNotificationTime(n.created_at)}
                            </p>
                          </div>
                          {unread ? (
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={(e) => {
                                e.stopPropagation()
                                markRead.mutate(n.id)
                              }}
                              disabled={markRead.isPending}
                            >
                              <Check className="mr-1 h-4 w-4" aria-hidden="true" />
                              <span className="hidden sm:inline">Mark read</span>
                            </Button>
                          ) : (
                            <ChevronRight
                              className="mt-1 h-4 w-4 shrink-0 text-muted-foreground"
                              aria-hidden="true"
                            />
                          )}
                        </CardContent>
                      </Card>
                    </li>
                  )
                })}
              </ul>
            </section>
          ))}
        </div>
      )}
    </div>
  )
}
