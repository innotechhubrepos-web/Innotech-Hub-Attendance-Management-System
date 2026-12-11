# Milestone 17: Activity Templates, Reports & Phase 3 Final Verification

**Status**: Implementation Ready  
**Created**: 2026-07-30  
**Author**: User (with context from M16)

---

## Overview

Milestone 17 completes Phase 3 by implementing:
1. **Activity Templates** — administrator-managed templates for creating consistent activities
2. **Activity Reports** — backend-generated reports on activity completion and performance
3. **Performance Optimization** — lazy loading, query caching, rendering optimization
4. **Accessibility** — keyboard navigation, color-independent status, screen reader support
5. **Comprehensive Testing** — unit, integration, and permission tests

This milestone focuses on **implementation only** (no planning/design docs). All features are incremental extensions of existing M12-M16 infrastructure.

---

## Requirements

### 1. Activity Templates

#### 1.1 Template Management Page (Admin)

Create administrator Template Management page accessible at `/admin/templates`.

**Features:**
- Display available templates in a paginated, sortable list
- Search templates by name or description
- Filter templates where supported (e.g., by category)
- Display template card showing name, description, activity type, hours estimate, evidence requirements
- Display empty state when no templates exist
- "Create Template" button to open creation form
- "Edit Template" button for each template (where user has permission)

#### 1.2 Template Creation

**Form Fields:**
- Name (required, unique)
- Description
- Activity Type (select from existing types)
- Hours Estimate (numeric)
- Evidence Requirements (checklist: photo, GPS, video, document, notes)
- Suggested Description/Guidance (for members)

**Behavior:**
- Validate template information on form submission
- Submit template creation request to backend
- Display backend validation errors if submission fails
- Prevent duplicate submissions (disable button during submission)
- Refresh template list after successful creation
- Return to template management page after success

#### 1.3 Template Editing

**Features:**
- Support editing templates where permissions allow
- Pre-populate form with current template information
- Validate all changes before submission
- Submit updates to backend
- Refresh template state after successful update
- Return to template management page after success
- If no permission, show read-only template details

#### 1.4 Apply Template Workflow

Create workflow to apply templates when creating activities.

**Workflow:**
1. When creating an activity, show available templates
2. Display template preview (name, description, hours, evidence requirements, suggested guidance)
3. Show generated activity information before confirmation (where applicable)
4. Member confirms template application
5. Submit template application request to backend
6. Display progress indicator during submission
7. On success, redirect to activity list
8. Refresh activity list after success
9. Treat generated activities as independent records (no bidirectional link to template)

---

### 2. Activity Reports

#### 2.1 Report Display

Create activity reporting interface accessible at `/admin/reports`.

**Features:**
- Display activity reporting options
- Show available report types:
  - Activity Completion Report (by status, completion rate, timeline)
  - Activity Performance Report (hours, difficulty, evidence quality)
  - Member Activity Summary (per-member activity statistics)
  - Activity Trend Report (historical trends, comparative analysis)
- Display report generation state (loading, ready, failed)
- Display report availability (with generation timestamp)
- Download completed reports in available formats
- Handle generation failures with error messages
- Handle download failures gracefully

#### 2.2 Report Generation

**Behavior:**
- Request backend-generated Activity reports
- Do not calculate authoritative Activity statistics locally (all calculations on backend)
- Support multiple report formats (PDF, CSV, Excel)
- Show generation progress
- Cache generated reports appropriately
- Poll for report status if backend supports async generation
- Display clear error messages if generation fails

---

### 3. Performance Optimization

#### 3.1 Lazy Loading

Implement lazy loading where appropriate:
- **Activity Management** — lazy load activity list pages
- **Activity Templates** — lazy load templates list
- **Review Queue** — lazy load review queue (pagination)
- **Activity Reports** — lazy load report generation and display
- **Evidence Previews** — lazy load large evidence files/previews

#### 3.2 Query Optimization

- **Activity List Rendering** — optimize for large datasets (memoization, virtualization if needed)
- **Evidence Gallery Rendering** — optimize image/video rendering
- **Avoid Unnecessary Refetches** — use React Query cache appropriately
- **TanStack Query Caching** — configure appropriate stale times and cache behaviors
- **Performance Verification** — test performance with large Activity datasets

---

### 4. Accessibility

#### 4.1 Keyboard Navigation

- Verify full keyboard navigation through all Activity Management features
- All controls accessible via Tab, Enter, Space
- No keyboard traps
- Logical tab order

#### 4.2 Color Independence

- Verify Activity status is **not** communicated by color alone
- Verify Activity priority is **not** communicated by color alone
- All status indicators include text labels or icons

#### 4.3 Evidence Controls

- Verify evidence gallery controls are accessible
- Verify video player controls are keyboard accessible
- Upload progress announced appropriately for screen readers

#### 4.4 Review Feedback Accessibility

- Verify review feedback is accessible to screen readers
- Timeline reading order is correct
- Focus management after dialogs and form submissions

---

### 5. Testing

#### 5.1 Unit Tests

Test the following components and utilities:
- [ ] Activity components (all component logic)
- [ ] Assignment components
- [ ] Progress components
- [ ] Evidence components
- [ ] Review components
- [ ] Template components
- [ ] Activity hooks (all hook logic)
- [ ] Activity validation (validation utilities)

#### 5.2 Integration Tests

Test complete workflows:
- [ ] Activity creation workflow
- [ ] Activity publishing workflow
- [ ] Individual assignment to member
- [ ] Bulk assignment to multiple members
- [ ] Assignment conflict handling
- [ ] Activity start workflow
- [ ] Progress submission
- [ ] Evidence upload
- [ ] Activity submission for review
- [ ] Needs Changes workflow
- [ ] Corrected resubmission workflow
- [ ] Activity verification
- [ ] Template application workflow
- [ ] Activity report generation and download
- [ ] Activity History display
- [ ] Offline synchronization (if applicable)

#### 5.3 Permission Tests

Verify authorization is correctly enforced:
- [ ] Verify members **cannot** create activities
- [ ] Verify members **cannot** assign volunteers
- [ ] Verify members **cannot** review submissions
- [ ] Verify members **cannot** manage templates
- [ ] Verify members **cannot** access another member's assignments
- [ ] Verify administrators can access approved management workflows
- [ ] Verify unauthorized responses are handled correctly

---

## Architecture

### File Structure (New/Modified)

**New Components:**
- `src/components/templates/TemplateManagementPage.tsx` — Template list and actions
- `src/components/templates/TemplateForm.tsx` — Create/edit form
- `src/components/templates/TemplatePreview.tsx` — Template preview for application
- `src/components/templates/ApplyTemplateWorkflow.tsx` — Application workflow
- `src/components/reporting/ActivityReportPage.tsx` — Report display and download
- `src/components/reporting/ReportGenerator.tsx` — Report generation UI

**New Pages:**
- `src/pages/admin/AdminTemplatesPage.tsx`
- `src/pages/admin/AdminReportsPage.tsx`

**Modified Services:**
- `src/services/activity-management-service.ts` — Add template + reporting methods

**Modified Hooks:**
- `src/hooks/use-activity-management.ts` — Add template + reporting hooks

**Modified Types:**
- `src/types/activity.ts` — Add Template, Report types

**Modified Routes:**
- `src/routes/AppRoutes.tsx` — Add template and report routes

### API Integration

**New Service Methods:**

```typescript
// Template management
async getTemplates(filters?: TemplateFilters): Promise<Template[]>
async getTemplate(id: string): Promise<Template>
async createTemplate(data: CreateTemplateInput): Promise<Template>
async updateTemplate(id: string, data: UpdateTemplateInput): Promise<Template>
async deleteTemplate(id: string): Promise<void>

// Template application
async applyTemplate(assignmentId: string, templateId: string): Promise<Activity>

// Reporting
async getReports(): Promise<Report[]>
async generateReport(type: ReportType, options?: ReportOptions): Promise<Report>
async getReportStatus(reportId: string): Promise<ReportStatus>
async downloadReport(reportId: string, format: 'pdf' | 'csv' | 'xlsx'): Promise<Blob>
```

**New Hooks:**

```typescript
// Queries
useTemplates(filters?, options?)
  → { data, isLoading, error }

useTemplate(id, options?)
  → { data, isLoading, error }

useReports(options?)
  → { data, isLoading, error }

useReportStatus(reportId, options?)
  → { data, isLoading, error }

// Mutations
useCreateTemplate()
  → { mutateAsync, isPending, error }

useUpdateTemplate()
  → { mutateAsync, isPending, error }

useApplyTemplate()
  → { mutateAsync, isPending, error }

useGenerateReport()
  → { mutateAsync, isPending, error }

useDownloadReport()
  → { mutateAsync, isPending, error }
```

### Types

```typescript
interface Template {
  id: string
  name: string
  description?: string
  activity_type: string
  hours_estimate: number
  evidence_requirements: EvidenceRequirement[]
  suggested_guidance?: string
  created_by_user_id: string
  created_date: string
  updated_date: string
}

interface TemplateFilters {
  search?: string
  category?: string
  skip?: number
  limit?: number
}

interface Report {
  id: string
  type: ReportType
  generated_date: string
  generated_by_user_id: string
  status: 'generating' | 'ready' | 'failed'
  error_message?: string
  formats_available: ('pdf' | 'csv' | 'xlsx')[]
}

type ReportType = 
  | 'completion'
  | 'performance'
  | 'member_summary'
  | 'trend'
```

---

## Implementation Notes

### Key Principles

1. **Reuse existing patterns** — follow M16 component/hook/service patterns
2. **Backend-authoritative** — all business logic and calculations on backend
3. **No scope creep** — implement only documented features
4. **Performance-first** — implement lazy loading and caching from the start
5. **Accessibility-first** — keyboard navigation and screen reader support built-in

### Integration Points

- **Templates** integrate with existing activity creation (M12-M13)
- **Reports** read from activity completion history (M16)
- **Lazy loading** applied to Activity Management pages (M14-M16)
- **Accessibility** applies to all Activity Management components (M12-M17)

### Backend Dependencies

- Template CRUD endpoints
- Template application endpoint
- Report generation and download endpoints
- All endpoints must follow contract envelope (Phase-1 or Phase-2)

---

## Success Criteria

- [ ] All M17 requirements implemented
- [ ] Build: `tsc --noEmit` clean
- [ ] ESLint: 0 errors
- [ ] Tests: All passing (existing + new unit/integration/permission tests)
- [ ] No regressions from M12-M16
- [ ] Accessibility: WCAG Level A compliant
- [ ] Performance: Verified with large datasets
- [ ] Documentation: Complete and accurate

---

## References

- M16 Quick Reference: `MILESTONE_16_QUICK_REFERENCE.md`
- M16 Implementation: `MILESTONE_16_IMPLEMENTATION_COMPLETE.md`
- Activity Types: `src/types/activity.ts`
- Activity Service: `src/services/activity-management-service.ts`
- Activity Hooks: `src/hooks/use-activity-management.ts`

