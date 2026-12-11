import { logger } from '@/lib/logger'
/**
 * Template Management Page — Module 13
 *
 * Administrator interface for managing activity templates.
 * Features: list, create, delete, apply templates.
 */

import { useNavigate } from 'react-router-dom'
import {
  Plus,
  ChevronRight,
  Calendar,
  AlertCircle,
  Loader2,
} from 'lucide-react'
import {
  useActivityTemplatesWithFilters,
  useDeleteTemplate,
} from '@/hooks/use-activity-management'
import { PageHeader } from '@/pages/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'

export function TemplateManagementPage() {
  const navigate = useNavigate()

  const {
    data: templates = [],
    isLoading,
    error,
    refetch,
  } = useActivityTemplatesWithFilters()

  const deleteTemplateMutation = useDeleteTemplate()

  const handleCreateTemplate = () => {
    navigate('/admin/templates/create')
  }

  const handleTemplateClick = (templateId: string) => {
    navigate(`/admin/templates/${templateId}`)
  }

  const handleApplyTemplate = (templateId: string, e: React.MouseEvent) => {
    e.stopPropagation()
    navigate(`/admin/templates/${templateId}/apply`)
  }

  const handleDeleteTemplate = async (templateId: string, e: React.MouseEvent) => {
    e.stopPropagation()
    if (confirm('Are you sure you want to delete this template?')) {
      try {
        await deleteTemplateMutation.mutateAsync(templateId)
      } catch (error) {
        logger.error('Failed to delete template:', error)
      }
    }
  }

  return (
    <div className="space-y-6 py-8">
      <PageHeader
        title="Activity Templates"
        description="Manage reusable activity templates for standardized task creation"
        actions={
          <Button onClick={handleCreateTemplate} className="gap-2">
            <Plus className="h-4 w-4" />
            Create Template
          </Button>
        }
      />

      {/* Loading State */}
      {isLoading && (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <Card key={i} className="animate-pulse">
              <CardContent className="h-32 pt-6" />
            </Card>
          ))}
        </div>
      )}

      {/* Error State */}
      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            Failed to load templates. Please try refreshing.
            <Button onClick={() => refetch()} variant="ghost" size="sm" className="ml-2">
              Retry
            </Button>
          </AlertDescription>
        </Alert>
      )}

      {/* Empty State */}
      {!isLoading && !error && templates.length === 0 && (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <Calendar className="h-12 w-12 text-gray-300 mb-4" />
            <p className="text-center text-lg font-medium text-gray-600 mb-2">No templates yet</p>
            <p className="text-center text-sm text-gray-500 mb-4">
              Create your first template to get started
            </p>
            <Button onClick={handleCreateTemplate} className="gap-2">
              <Plus className="h-4 w-4" />
              Create Template
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Templates List */}
      {!isLoading && !error && templates.length > 0 && (
        <div className="space-y-3">
          {templates.map((template) => (
            <Card
              key={template.template_id}
              onClick={() => handleTemplateClick(template.template_id)}
              className="cursor-pointer transition-all hover:shadow-md"
            >
              <CardContent className="pt-6">
                <div className="flex items-start justify-between">
                  <div className="flex-1 space-y-2">
                    <h3 className="font-semibold text-lg">{template.name}</h3>

                    <div className="flex flex-wrap gap-4 text-sm text-gray-600">
                      <div className="flex items-center gap-1">
                        <Calendar className="h-4 w-4" />
                        <span>{template.event_type}</span>
                      </div>
                      <span>{template.activities} activities</span>
                      <span>Created {new Date(template.created_at).toLocaleDateString()}</span>
                    </div>

                    <div className="flex gap-2 pt-2">
                      <Button
                        onClick={(e) => handleApplyTemplate(template.template_id, e)}
                        size="sm"
                        className="bg-green-600 hover:bg-green-700"
                      >
                        Apply Template
                      </Button>
                      <Button
                        onClick={(e) => {
                          e.stopPropagation()
                          navigate(`/admin/templates/${template.template_id}/edit`)
                        }}
                        size="sm"
                        variant="outline"
                      >
                        Edit
                      </Button>
                      <Button
                        onClick={(e) => handleDeleteTemplate(template.template_id, e)}
                        size="sm"
                        variant="outline"
                        disabled={deleteTemplateMutation.isPending}
                      >
                        {deleteTemplateMutation.isPending ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          'Delete'
                        )}
                      </Button>
                    </div>
                  </div>

                  <ChevronRight className="h-5 w-5 text-gray-400 flex-shrink-0" />
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
