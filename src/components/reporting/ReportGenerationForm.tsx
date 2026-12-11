/**
 * Report Generation Form Component
 * 
 * Form for selecting report type, format, and generation options.
 */

import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import type { ReportType, ReportFormat } from '@/types/activity'

interface ReportGenerationFormProps {
  onSubmit: (payload: {
    type: ReportType
    format?: ReportFormat
    options?: Record<string, unknown>
  }) => void | Promise<void>
  isLoading?: boolean
  onCancel?: () => void
}

const REPORT_TYPES: Array<{
  value: ReportType
  label: string
  description: string
}> = [
  {
    value: 'completion',
    label: 'Completion Report',
    description: 'Track activity completion by status and timeline',
  },
  {
    value: 'performance',
    label: 'Performance Report',
    description: 'Analyze hours logged, difficulty, and evidence quality',
  },
  {
    value: 'member_summary',
    label: 'Member Summary',
    description: 'Per-member activity statistics and participation',
  },
  {
    value: 'trend',
    label: 'Trend Report',
    description: 'Historical trends and comparative analysis',
  },
]

const FORMATS: Array<{ value: ReportFormat; label: string }> = [
  { value: 'pdf', label: 'PDF' },
  { value: 'csv', label: 'CSV' },
  { value: 'xlsx', label: 'Excel' },
]

/**
 * Report Generation Form
 */
export function ReportGenerationForm({
  onSubmit,
  isLoading = false,
  onCancel,
}: ReportGenerationFormProps) {
  const [reportType, setReportType] = useState<ReportType>('completion')
  const [format, setFormat] = useState<ReportFormat>('pdf')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()

    const options: Record<string, unknown> = {}
    if (dateFrom) options.date_from = dateFrom
    if (dateTo) options.date_to = dateTo

    onSubmit({
      type: reportType,
      format,
      options: Object.keys(options).length > 0 ? options : undefined,
    })
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* Report Type */}
      <div className="space-y-3">
        <Label className="text-base font-semibold">Report Type *</Label>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {REPORT_TYPES.map((type) => (
            <Card
              key={type.value}
              className={`cursor-pointer transition-colors ${
                reportType === type.value
                  ? 'border-primary bg-primary/5'
                  : 'border-border hover:border-primary/50'
              }`}
              onClick={() => setReportType(type.value)}
            >
              <CardContent className="p-4">
                <div className="flex items-start gap-3">
                  <input
                    type="radio"
                    name="report_type"
                    value={type.value}
                    checked={reportType === type.value}
                    onChange={(e) => setReportType(e.target.value as ReportType)}
                    className="mt-1"
                  />
                  <div>
                    <p className="font-medium">{type.label}</p>
                    <p className="text-sm text-muted-foreground">{type.description}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>

      {/* Format */}
      <div className="space-y-2">
        <Label htmlFor="format">Download Format *</Label>
        <Select value={format} onValueChange={(value) => setFormat(value as ReportFormat)}>
          <SelectTrigger id="format">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {FORMATS.map((fmt) => (
              <SelectItem key={fmt.value} value={fmt.value}>
                {fmt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Date Range */}
      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-2">
          <Label htmlFor="date_from">From Date (optional)</Label>
          <Input
            id="date_from"
            type="date"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="date_to">To Date (optional)</Label>
          <Input
            id="date_to"
            type="date"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
          />
        </div>
      </div>

      {/* Actions */}
      <div className="flex gap-2 justify-end pt-4 border-t">
        {onCancel && (
          <Button type="button" variant="outline" onClick={onCancel} disabled={isLoading}>
            Cancel
          </Button>
        )}
        <Button type="submit" disabled={isLoading}>
          {isLoading ? 'Generating...' : 'Generate Report'}
        </Button>
      </div>
    </form>
  )
}
