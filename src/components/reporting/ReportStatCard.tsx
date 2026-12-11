import { Card, CardContent } from '@/components/ui/card'
import { formatNumber, formatPercentage } from '@/lib/reporting-utils'

interface ReportStatCardProps {
  label: string
  value: number | string
  subValue?: string
  variant?: 'default' | 'success' | 'warning' | 'danger'
  format?: 'number' | 'percentage' | 'text'
  icon?: React.ReactNode
}

/**
 * Reusable card for displaying report statistics.
 * Shows a labeled value with optional sub-value and styling variants.
 */
export function ReportStatCard({
  label,
  value,
  subValue,
  variant = 'default',
  format = 'text',
  icon,
}: ReportStatCardProps) {
  const getVariantColor = () => {
    switch (variant) {
      case 'success':
        return 'text-green-600'
      case 'warning':
        return 'text-yellow-600'
      case 'danger':
        return 'text-red-600'
      default:
        return 'text-foreground'
    }
  }

  const formatValue = (val: number | string): string => {
    if (typeof val === 'string') return val
    if (format === 'percentage') return formatPercentage(val)
    if (format === 'number') return formatNumber(val)
    return val.toString()
  }

  return (
    <Card>
      <CardContent className="pt-4">
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <p className="text-sm font-medium text-muted-foreground">{label}</p>
            {icon && <div className="text-muted-foreground">{icon}</div>}
          </div>
          <p className={`text-2xl font-bold ${getVariantColor()}`}>
            {formatValue(value)}
          </p>
          {subValue && (
            <p className="text-xs text-muted-foreground">{subValue}</p>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
