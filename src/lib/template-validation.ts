/**
 * Template Validation Utilities — Milestone 17
 * 
 * Client-side validation helpers for template forms.
 * Validates all template fields with consistent error messages.
 */

/**
 * Validate template name.
 * Required, max 255 characters.
 */
export function validateTemplateName(value: string): { valid: boolean; error?: string } {
  if (!value || !value.trim()) {
    return { valid: false, error: 'Template name is required' }
  }
  if (value.length > 255) {
    return { valid: false, error: 'Template name must not exceed 255 characters' }
  }
  return { valid: true }
}

/**
 * Validate template description.
 * Required, max 1000 characters.
 */
export function validateTemplateDescription(value: string): { valid: boolean; error?: string } {
  if (!value || !value.trim()) {
    return { valid: false, error: 'Template description is required' }
  }
  if (value.length > 1000) {
    return { valid: false, error: 'Template description must not exceed 1000 characters' }
  }
  return { valid: true }
}

/**
 * Validate template category.
 * Must be one of the valid categories.
 */
export function validateCategory(value: string): { valid: boolean; error?: string } {
  const validCategories = [
    'training',
    'community_service',
    'event_support',
    'administrative',
    'other',
  ]
  if (!value || !value.trim()) {
    return { valid: false, error: 'Category is required' }
  }
  if (!validCategories.includes(value)) {
    return {
      valid: false,
      error: `Category must be one of: ${validCategories.join(', ')}`,
    }
  }
  return { valid: true }
}

/**
 * Validate priority level.
 * Must be one of the valid priorities.
 */
export function validatePriority(value: string): { valid: boolean; error?: string } {
  const validPriorities = ['low', 'medium', 'high', 'urgent']
  if (value && !validPriorities.includes(value)) {
    return {
      valid: false,
      error: `Priority must be one of: ${validPriorities.join(', ')}`,
    }
  }
  return { valid: true }
}

/**
 * Validate estimated hours.
 * Optional, but if provided must be non-negative and max 1000.
 */
export function validateHours(value: number | string | undefined): { valid: boolean; error?: string } {
  if (value === undefined || value === '' || value === null) {
    return { valid: true }
  }

  const hours = typeof value === 'string' ? parseFloat(value) : value

  if (isNaN(hours)) {
    return { valid: false, error: 'Hours must be a valid number' }
  }

  if (hours < 0) {
    return { valid: false, error: 'Hours must be non-negative' }
  }

  if (hours > 1000) {
    return { valid: false, error: 'Hours must not exceed 1000' }
  }

  return { valid: true }
}

/**
 * Validate evidence requirements array structure.
 * Each item must have type and required boolean.
 */
export function validateEvidenceRequirements(
  value: unknown,
): { valid: boolean; error?: string } {
  if (!Array.isArray(value)) {
    return { valid: true } // Optional field
  }

  for (const item of value) {
    if (!item || typeof item !== 'object') {
      return { valid: false, error: 'Invalid evidence requirement structure' }
    }

    const req = item as Record<string, unknown>
    if (!req.type || typeof req.type !== 'string') {
      return { valid: false, error: 'Each evidence requirement must have a type' }
    }

    if (typeof req.required !== 'boolean') {
      return { valid: false, error: 'Each evidence requirement must specify required as boolean' }
    }
  }

  return { valid: true }
}

/**
 * Validate suggested guidance text.
 * Optional, max 2000 characters.
 */
export function validateSuggestedGuidance(
  value: string | undefined,
): { valid: boolean; error?: string } {
  if (!value) {
    return { valid: true } // Optional
  }

  if (value.length > 2000) {
    return { valid: false, error: 'Guidance text must not exceed 2000 characters' }
  }

  return { valid: true }
}

/**
 * Complete template form validation.
 * Validates all fields and returns map of field errors.
 */
export interface TemplateFormData {
  name: string
  description: string
  category: string
  priority?: string
  hours_estimate?: number | string
  evidence_requirements?: Array<{ type: string; required: boolean; description?: string }>
  suggested_guidance?: string
  active?: boolean
}

export function validateTemplateForm(data: TemplateFormData): {
  isValid: boolean
  errors: Record<string, string>
} {
  const errors: Record<string, string> = {}

  // Name
  const nameResult = validateTemplateName(data.name)
  if (!nameResult.valid) {
    errors.name = nameResult.error || 'Invalid name'
  }

  // Description
  const descResult = validateTemplateDescription(data.description)
  if (!descResult.valid) {
    errors.description = descResult.error || 'Invalid description'
  }

  // Category
  const catResult = validateCategory(data.category)
  if (!catResult.valid) {
    errors.category = catResult.error || 'Invalid category'
  }

  // Priority (optional)
  if (data.priority) {
    const priResult = validatePriority(data.priority)
    if (!priResult.valid) {
      errors.priority = priResult.error || 'Invalid priority'
    }
  }

  // Hours (optional)
  if (data.hours_estimate !== undefined && data.hours_estimate !== '') {
    const hourResult = validateHours(data.hours_estimate)
    if (!hourResult.valid) {
      errors.hours_estimate = hourResult.error || 'Invalid hours'
    }
  }

  // Evidence requirements (optional)
  if (data.evidence_requirements) {
    const evidResult = validateEvidenceRequirements(data.evidence_requirements)
    if (!evidResult.valid) {
      errors.evidence_requirements = evidResult.error || 'Invalid evidence requirements'
    }
  }

  // Suggested guidance (optional)
  if (data.suggested_guidance) {
    const guidResult = validateSuggestedGuidance(data.suggested_guidance)
    if (!guidResult.valid) {
      errors.suggested_guidance = guidResult.error || 'Invalid guidance text'
    }
  }

  return {
    isValid: Object.keys(errors).length === 0,
    errors,
  }
}
