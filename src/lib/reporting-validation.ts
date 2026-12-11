/**
 * Reporting Validation Utilities — Milestone 17
 * 
 * Client-side validation helpers for report generation forms.
 */

/**
 * Validate report type.
 * Must be one of the valid types.
 */
export function validateReportType(value: string): { valid: boolean; error?: string } {
  const validTypes = ['completion', 'performance', 'member_summary', 'trend']
  if (!value || !value.trim()) {
    return { valid: false, error: 'Report type is required' }
  }
  if (!validTypes.includes(value)) {
    return {
      valid: false,
      error: `Report type must be one of: ${validTypes.join(', ')}`,
    }
  }
  return { valid: true }
}

/**
 * Validate report format.
 * Must be one of the valid formats.
 */
export function validateReportFormat(value: string): { valid: boolean; error?: string } {
  const validFormats = ['pdf', 'csv', 'xlsx']
  if (value && !validFormats.includes(value)) {
    return {
      valid: false,
      error: `Format must be one of: ${validFormats.join(', ')}`,
    }
  }
  return { valid: true }
}

/**
 * Validate date range.
 * from_date must be <= to_date, both must be valid ISO 8601 dates.
 */
export function validateDateRange(
  fromDate: string | undefined,
  toDate: string | undefined,
): { valid: boolean; error?: string } {
  // Both optional, but if provided must be valid
  if (!fromDate && !toDate) {
    return { valid: true }
  }

  const dateRegex = /^\d{4}-\d{2}-\d{2}$/
  if (fromDate && !dateRegex.test(fromDate)) {
    return { valid: false, error: 'From date must be in YYYY-MM-DD format' }
  }

  if (toDate && !dateRegex.test(toDate)) {
    return { valid: false, error: 'To date must be in YYYY-MM-DD format' }
  }

  if (fromDate && toDate) {
    const from = new Date(fromDate)
    const to = new Date(toDate)
    if (from > to) {
      return { valid: false, error: 'From date must be before or equal to To date' }
    }
  }

  return { valid: true }
}

/**
 * Validate category filter.
 * Must be one of the valid categories if provided.
 */
export function validateReportCategory(value: string | undefined): { valid: boolean; error?: string } {
  if (!value) {
    return { valid: true } // Optional
  }

  const validCategories = [
    'training',
    'community_service',
    'event_support',
    'administrative',
    'other',
  ]
  if (!validCategories.includes(value)) {
    return {
      valid: false,
      error: `Category must be one of: ${validCategories.join(', ')}`,
    }
  }

  return { valid: true }
}

/**
 * Validate priority filter.
 * Must be one of the valid priorities if provided.
 */
export function validateReportPriority(value: string | undefined): { valid: boolean; error?: string } {
  if (!value) {
    return { valid: true } // Optional
  }

  const validPriorities = ['low', 'medium', 'high', 'urgent']
  if (!validPriorities.includes(value)) {
    return {
      valid: false,
      error: `Priority must be one of: ${validPriorities.join(', ')}`,
    }
  }

  return { valid: true }
}

/**
 * Complete report generation form validation.
 */
export interface ReportFormData {
  type: string
  format?: string
  date_from?: string
  date_to?: string
  category?: string
  priority?: string
}

export function validateReportForm(data: ReportFormData): {
  isValid: boolean
  errors: Record<string, string>
} {
  const errors: Record<string, string> = {}

  // Type (required)
  const typeResult = validateReportType(data.type)
  if (!typeResult.valid) {
    errors.type = typeResult.error || 'Invalid type'
  }

  // Format (optional)
  if (data.format) {
    const formatResult = validateReportFormat(data.format)
    if (!formatResult.valid) {
      errors.format = formatResult.error || 'Invalid format'
    }
  }

  // Date range (optional but if provided must be valid)
  const dateResult = validateDateRange(data.date_from, data.date_to)
  if (!dateResult.valid) {
    errors.dateRange = dateResult.error || 'Invalid date range'
  }

  // Category (optional)
  if (data.category) {
    const catResult = validateReportCategory(data.category)
    if (!catResult.valid) {
      errors.category = catResult.error || 'Invalid category'
    }
  }

  // Priority (optional)
  if (data.priority) {
    const priResult = validateReportPriority(data.priority)
    if (!priResult.valid) {
      errors.priority = priResult.error || 'Invalid priority'
    }
  }

  return {
    isValid: Object.keys(errors).length === 0,
    errors,
  }
}
