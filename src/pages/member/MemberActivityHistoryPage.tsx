/**
 * Member Activity History Page — Phase 4: Member Activity History
 * Milestone 14 — Display complete audit trail of member activities
 */

import { useState, useMemo } from 'react'
import { AlertCircle, Calendar } from 'lucide-react'
import { useMemberActivityHistory } from '@/hooks/use-activity'
import type { ActivityHistoryItem } from '@/types/activity'
import { PageHeader } from '@/pages/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'

export function MemberActivityHistoryPage() {
  const [currentPage, setCurrentPage] = useState(0)
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null)
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const itemsPerPage = 20

  // Build params for the /activity/me endpoint
  const params = {
    skip: currentPage * itemsPerPage,
    limit: itemsPerPage,
    ...(selectedCategory && { filter_action: selectedCategory }),
    ...(dateFrom && { filter_date_from: dateFrom }),
    ...(dateTo && { filter_date_to: dateTo }),
  }

  // Fetch activity history using the correct hook that calls /activity/me
  const {
    data: historyResponse,
    isLoading,
    error,
    refetch,
  } = useMemberActivityHistory(params)

  const items: ActivityHistoryItem[] = historyResponse?.items || []
  const total = historyResponse?.total || 0
  const hasMore = (currentPage + 1) * itemsPerPage < total

  // Extract unique categories for filter
  const categories = useMemo<string[]>(() => {
    if (!historyResponse?.items) return []
    const cats = new Set<string>(historyResponse.items.map((item) => item.category))
    return Array.from(cats).sort()
  }, [historyResponse?.items])

  return (
    <div className="space-y-6 py-8">
      <PageHeader
        title="Activity History"
        description="View your complete activity audit trail"
      />

      {/* Filters */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Filters</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Category Filter */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Category
              </label>
              <select
                aria-label="Filter by category"
                value={selectedCategory || 'all'}
                onChange={(e) => {
                  setSelectedCategory(e.target.value === 'all' ? null : e.target.value)
                  setCurrentPage(0)
                }}
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="all">All Categories</option>
                {categories.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            {/* Date From */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                From Date
              </label>
              <Input
                type="date"
                value={dateFrom}
                onChange={(e) => {
                  setDateFrom(e.target.value)
                  setCurrentPage(0)
                }}
              />
            </div>

            {/* Date To */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                To Date
              </label>
              <Input
                type="date"
                value={dateTo}
                onChange={(e) => {
                  setDateTo(e.target.value)
                  setCurrentPage(0)
                }}
              />
            </div>
          </div>

          {/* Clear Filters Button */}
          {(selectedCategory || dateFrom || dateTo) && (
            <Button
              onClick={() => {
                setSelectedCategory(null)
                setDateFrom('')
                setDateTo('')
                setCurrentPage(0)
              }}
              variant="outline"
              size="sm"
              className="mt-4"
            >
              Clear Filters
            </Button>
          )}
        </CardContent>
      </Card>

      {/* Loading State */}
      {isLoading && (
        <div className="space-y-3">
          {[1, 2, 3, 4, 5].map((i) => (
            <Card key={i} className="animate-pulse">
              <CardContent className="h-24 pt-6" />
            </Card>
          ))}
        </div>
      )}

      {/* Error State */}
      {error && (
        <Card className="border-red-200 bg-red-50">
          <CardContent className="flex items-center gap-3 pt-6">
            <AlertCircle className="h-5 w-5 text-red-600" />
            <div>
              <p className="text-sm font-medium text-red-900">Failed to load history</p>
              <p className="text-sm text-red-700">Please try refreshing the page.</p>
            </div>
            <Button
              onClick={() => refetch()}
              variant="ghost"
              size="sm"
              className="ml-auto"
            >
              Retry
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Empty State */}
      {!isLoading && !error && items.length === 0 && (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <Calendar className="h-12 w-12 text-gray-300" />
            <p className="mt-4 text-center text-lg font-medium text-gray-600">
              No activities found
            </p>
            <p className="text-center text-sm text-gray-500">
              Your activity history will appear here as you complete assignments.
            </p>
          </CardContent>
        </Card>
      )}

      {/* History List */}
      {!isLoading && !error && items.length > 0 && (
        <div className="space-y-3">
          {items.map((item) => (
            <Card key={item.id} className="hover:shadow-md transition-shadow">
              <CardContent className="pt-6">
                <div className="space-y-2">
                  {/* Title */}
                  <h3 className="font-semibold">{item.title}</h3>

                  {/* Metadata */}
                  <div className="flex flex-wrap gap-2 text-sm text-gray-600">
                    <span className="inline-block px-2 py-1 rounded bg-gray-100">
                      {item.category}
                    </span>
                    <span className="inline-block px-2 py-1 rounded bg-gray-100">
                      {item.activity_type}
                    </span>
                  </div>

                  {/* Description */}
                  {item.description && (
                    <p className="text-sm text-gray-700 line-clamp-2">
                      {item.description}
                    </p>
                  )}

                  {/* Timestamp */}
                  <p className="text-xs text-gray-500">
                    {new Date(item.created_at).toLocaleString()}
                  </p>

                  {/* Extra Data Fields */}
                  {item.extra_data && Object.keys(item.extra_data).length > 0 && (
                    <div className="mt-2 text-xs text-gray-600 space-y-1">
                      {Object.entries(item.extra_data).map(([key, value]) => (
                        <p key={key}>
                          <span className="font-medium">{key}:</span> {String(value)}
                        </p>
                      ))}
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Pagination */}
      {!isLoading && !error && items.length > 0 && (
        <div className="flex items-center justify-between pt-4">
          <Button
            onClick={() => setCurrentPage(Math.max(0, currentPage - 1))}
            disabled={currentPage === 0}
            variant="outline"
          >
            Previous
          </Button>
          <span className="text-sm text-gray-600">
            Showing {currentPage * itemsPerPage + 1}-
            {Math.min((currentPage + 1) * itemsPerPage, total)} of {total}
          </span>
          <Button
            onClick={() => setCurrentPage(currentPage + 1)}
            disabled={!hasMore}
            variant="outline"
          >
            Next
          </Button>
        </div>
      )}
    </div>
  )
}
