/**
 * Template Filter Bar Component
 * 
 * Provides filtering options for templates (category, priority, etc.)
 */

import { Button } from '@/components/ui/button'
import type { ActivityCategory, ActivityPriority } from '@/types/activity'

interface TemplateFilterBarProps {
  selectedCategories?: string[]
  selectedPriorities?: string[]
  onCategoryChange?: (categories: string[]) => void
  onPriorityChange?: (priorities: string[]) => void
}

const CATEGORIES: ActivityCategory[] = [
  'training',
  'community_service',
  'event_support',
  'administrative',
  'other',
]

const PRIORITIES: ActivityPriority[] = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']

/**
 * Template Filter Bar
 */
export function TemplateFilterBar({
  selectedCategories = [],
  selectedPriorities = [],
  onCategoryChange,
  onPriorityChange,
}: TemplateFilterBarProps) {
  const toggleCategory = (category: string) => {
    const newCategories = selectedCategories.includes(category)
      ? selectedCategories.filter((c) => c !== category)
      : [...selectedCategories, category]
    onCategoryChange?.(newCategories)
  }

  const togglePriority = (priority: string) => {
    const newPriorities = selectedPriorities.includes(priority)
      ? selectedPriorities.filter((p) => p !== priority)
      : [...selectedPriorities, priority]
    onPriorityChange?.(newPriorities)
  }

  return (
    <div className="space-y-3">
      {/* Categories */}
      <div>
        <p className="text-sm font-medium mb-2">Categories</p>
        <div className="flex flex-wrap gap-2">
          {CATEGORIES.map((category) => (
            <Button
              key={category}
              variant={selectedCategories.includes(category) ? 'default' : 'outline'}
              size="sm"
              onClick={() => toggleCategory(category)}
              className="capitalize"
            >
              {category.replace('_', ' ')}
            </Button>
          ))}
        </div>
      </div>

      {/* Priorities */}
      <div>
        <p className="text-sm font-medium mb-2">Priorities</p>
        <div className="flex flex-wrap gap-2">
          {PRIORITIES.map((priority) => (
            <Button
              key={priority}
              variant={selectedPriorities.includes(priority) ? 'default' : 'outline'}
              size="sm"
              onClick={() => togglePriority(priority)}
              className="capitalize"
            >
              {priority}
            </Button>
          ))}
        </div>
      </div>

      {/* Clear filters */}
      {(selectedCategories.length > 0 || selectedPriorities.length > 0) && (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => {
            onCategoryChange?.([])
            onPriorityChange?.([])
          }}
        >
          Clear filters
        </Button>
      )}
    </div>
  )
}
