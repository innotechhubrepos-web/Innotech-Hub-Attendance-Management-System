/**
 * Template Card Component — Module 13
 *
 * Displays a template in card format with key information and actions.
 * Per API Contract: ActivityTemplate has template_id, name, event_type, activities[].
 */

import { Pencil, Eye } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import type { ActivityTemplate } from '@/types/activity'

interface TemplateCardProps {
  template: ActivityTemplate
  onEdit?: () => void
  onView?: () => void
}

export function TemplateCard({ template, onEdit, onView }: TemplateCardProps) {
  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardHeader>
        <div className="flex items-start justify-between gap-2">
          <div className="flex-1 min-w-0">
            <CardTitle className="truncate">{template.name}</CardTitle>
          </div>
          <Badge variant="secondary" className="whitespace-nowrap">
            {template.event_type}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="text-sm text-muted-foreground">
          {template.activities.length} activities
        </div>

        {template.activities.length > 0 && (
          <div className="space-y-1">
            {template.activities.slice(0, 3).map((activity, index) => (
              <p key={index} className="text-sm truncate">
                {index + 1}. {activity.title}
              </p>
            ))}
            {template.activities.length > 3 && (
              <p className="text-xs text-muted-foreground">
                +{template.activities.length - 3} more…
              </p>
            )}
          </div>
        )}

        <div className="flex gap-2 pt-2">
          <Button variant="outline" size="sm" onClick={onView} className="flex-1">
            <Eye className="mr-2 h-4 w-4" />
            View
          </Button>
          <Button variant="outline" size="sm" onClick={onEdit} className="flex-1">
            <Pencil className="mr-2 h-4 w-4" />
            Edit
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
