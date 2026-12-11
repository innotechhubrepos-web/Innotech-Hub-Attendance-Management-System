# Design Document — Milestone 17: Templates, Reports & Phase 3 Final Verification

**Version**: 1.0  
**Status**: Complete  
**Date**: August 2, 2026  

---

## 1. High-Level Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────┐
│            ADMIN MANAGEMENT LAYER                       │
│         (Milestone 17 — Phase 3 Completion)            │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │   Template   │  │   Apply      │  │   Activity   │ │
│  │  Management  │  │   Template   │  │   Reports    │ │
│  │     Page     │  │   Workflow   │  │    Page      │ │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘ │
│         │                 │                 │           │
│         └─────────────────┼─────────────────┘           │
│                           │                             │
│  ┌────────────────────────▼─────────────────────────┐  │
│  │         React Query (Admin Data Management)      │  │
│  │  - useActivityTemplates                          │  │
│  │  - useReportList, useGenerateReport              │  │
│  │  - Proper caching and invalidation               │  │
│  └────────┬───────────────────────────┬─────────────┘  │
│           │                           │                 │
│  ┌────────▼──────────────┐  ┌────────▼──────────────┐  │
│  │ Template Service      │  │ Reporting Service    │  │
│  │                       │  │                      │  │
│  │ + listTemplates       │  │ + listReports        │  │
│  │ + getTemplate         │  │ + generateReport     │  │
│  │ + createTemplate      │  │ + getReportStatus    │  │
│  │ + updateTemplate      │  │ + downloadReport     │  │
│  │ + applyTemplate       │  │                      │  │
│  └────────┬──────────────┘  └────────┬──────────────┘  │
│           │                          │                  │
│  ┌────────▼──────────────────────────▼──────────────┐  │
│  │       Centralized API Client                     │  │
│  │       (activity-management-service)              │  │
│  └─────────┬──────────────────────────┬────────────┘  │
│            │                          │                 │
└────────────┼──────────────────────────┼─────────────────┘
             │                          │
         ┌───▼──────────────┬───────────▼────┐
         │   BACKEND API    │                │
         ├──────────────────┤                │
         │ Template Endpoints   ← HTTP     │
         │ Report Endpoints    ← Error H.  │
         └──────────────────┴────────────────┘
```

---

## 2. Component Architecture

### Admin Pages

#### TemplateManagementPage

```typescript
interface TemplateManagementPageProps {
  // no props - uses hooks
}

// Component Flow:
// 1. Load templates (useActivityTemplates with pagination)
// 2. Display list with search/filter
// 3. On create → navigate to TemplateCreatePage
// 4. On edit → navigate to TemplateEditPage
// 5. On apply → navigate to ApplyTemplatePage
// 6. Handle loading, error, empty states

// Features:
// - Search templates by name/description
// - Filter by category and priority
// - Pagination (20 items/page)
// - Create, edit, delete, apply actions
// - Lazy loaded page for performance
```

#### TemplateCreatePage

```typescript
interface TemplateCreatePageProps {
  // no props
}

// Component Flow:
// 1. Display template creation form
// 2. Form fields: name (required), category (required), description, priority, hours, criteria
// 3. On submit → validate and call useCreateTemplate
// 4. On success → navigate to management page
// 5. On error → display field errors and retain form data
// 6. Duplicate prevention with 5-second throttle

// Features:
// - Full form validation
// - Backend error display
// - Form data retention on error
// - Success confirmation
```

#### ApplyTemplatePage

```typescript
interface ApplyTemplatePageProps {
  templateId?: string
}

// Component Flow:
// 1. Display template preview
// 2. Show generated activity information
// 3. On confirm → call useApplyTemplate
// 4. Display progress during generation
// 5. On success → show confirmation with activity ID
// 6. On error → display error message

// Features:
// - Template preview with all details
// - Generated activity information
// - Progress indication
// - Confirmation and error states
```

#### ActivityReportsPage

```typescript
interface ActivityReportsPageProps {
  // no props - uses hooks
}

// Component Flow:
// 1. Display report type options
// 2. Show report generation options (date range, filters)
// 3. On submit → call useGenerateReport
// 4. Display report generation status
// 5. When ready → show download button
// 6. On error → display error with retry option

// Features:
// - Report type selection
// - Generation options/filters
// - Progress indication
// - Download support (PDF, CSV, Excel)
// - Error handling and retry
```

---

## 3. Data Flow

### Flow 1: Create Template

```
User navigates to template management
         ↓
Clicks "Create Template"
         ↓
TemplateCreatePage loads
         ↓
User fills form with template details
         ↓
User clicks "Create"
         ↓
Frontend validates form
         ↓
useCreateTemplate mutation triggered
         ↓
POST /templates with template data
         ↓
Backend validates and creates template
         ↓
React Query invalidates useActivityTemplates
         ↓
TemplateManagementPage refetches and updates list
         ↓
New template appears in list
         ↓
Success message displayed
```

### Flow 2: Apply Template

```
User selects template to apply
         ↓
ApplyTemplatePage loads with preview
         ↓
User reviews generated activity information
         ↓
User confirms application
         ↓
useApplyTemplate mutation triggered
         ↓
POST /templates/apply with template_id
         ↓
Backend generates activity from template
         ↓
Backend returns created activity
         ↓
React Query invalidates activity lists
         ↓
Success message with activity ID shown
         ↓
User can navigate to created activity
```

### Flow 3: Generate Report

```
User navigates to reports
         ↓
Selects report type and options
         ↓
useGenerateReport mutation triggered
         ↓
POST /reports/generate with type and filters
         ↓
Backend queues report generation
         ↓
Progress indicator displayed
         ↓
Poll report status with useReportStatus
         ↓
When ready → show download button
         ↓
User clicks download
         ↓
GET /reports/{id}/download with format
         ↓
File downloaded to user's device
```

---

## 4. React Query Strategy

### Configuration

```typescript
// Template hooks
export function useActivityTemplates(filters?: TemplateFilters) {
  return useQuery({
    queryKey: ['templates', filters],
    queryFn: () => activityManagementService.listTemplates(filters),
    staleTime: 5 * 60_000, // 5 minutes
    gcTime: 30 * 60_000, // 30 minutes
    retry: 2,
  })
}

// Template creation mutation
export function useCreateTemplate() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (payload: CreateTemplateRequest) =>
      activityManagementService.createTemplate(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['templates'] })
    },
  })
}

// Report generation
export function useGenerateReport() {
  return useMutation({
    mutationFn: (payload: GenerateReportRequest) =>
      activityManagementService.generateReport(payload),
    retry: 0, // No auto-retry for async operations
  })
}

// Report status polling
export function useReportStatus(reportId: string) {
  return useQuery({
    queryKey: ['report-status', reportId],
    queryFn: () => activityManagementService.getReportStatus(reportId),
    refetchInterval: 3000, // Poll every 3 seconds
    enabled: !!reportId,
  })
}
```

### Cache Invalidation

```typescript
// After template creation/update/delete
queryClient.invalidateQueries({ queryKey: ['templates'] })
queryClient.invalidateQueries({ queryKey: ['activities'] }) // Activities may use templates

// After report generation
queryClient.invalidateQueries({ queryKey: ['reports'] })
```

---

## 5. Lazy Loading Strategy

### Code Splitting

```typescript
// In router configuration
const TemplateManagementPage = lazy(() => 
  import('@/pages/admin/TemplateManagementPage')
)
const ActivityReportsPage = lazy(() =>
  import('@/pages/admin/ActivityReportsPage')
)

// Wrap with Suspense
<Suspense fallback={<LoadingPage />}>
  <Route path="/admin/templates" element={<TemplateManagementPage />} />
  <Route path="/admin/reports" element={<ActivityReportsPage />} />
</Suspense>
```

### Evidence Lazy Loading

```typescript
// Use react-lazyload or Intersection Observer
<LazyLoad height={200} offset={100}>
  <img src={imageUrl} alt="evidence" />
</LazyLoad>
```

### Virtual Scrolling

```typescript
// For large template/activity lists
import { FixedSizeList } from 'react-window'

<FixedSizeList
  height={600}
  itemCount={templates.length}
  itemSize={80}
>
  {({ index, style }) => (
    <TemplateItem 
      key={templates[index].id}
      template={templates[index]}
      style={style}
    />
  )}
</FixedSizeList>
```

---

## 6. Accessibility Implementation

### Keyboard Navigation

```typescript
// Use semantic HTML
<button onClick={handleCreate}>Create Template</button>

// Proper tabIndex
<div tabIndex={0} role="tab">Content</div>

// Keyboard event handling
function handleKeyPress(e: KeyboardEvent) {
  if (e.key === 'Enter') handleSubmit()
  if (e.key === 'Escape') handleCancel()
}
```

### Status Communication

```typescript
// Don't rely on color alone
<div className="flex items-center gap-2">
  <div className="h-3 w-3 rounded-full bg-red-500" aria-label="High priority" />
  <span>High Priority</span>
</div>

// Proper ARIA labels
<span aria-label="Status: In Progress">
  <Icon /> In Progress
</span>
```

### Screen Reader Support

```typescript
// Announce progress
<div aria-live="polite" aria-atomic="true">
  Generating report: 45% complete
</div>

// Semantic HTML
<main>
  <section>
    <h1>Templates</h1>
  </section>
</main>

// Form labels
<label htmlFor="template-name">Template Name</label>
<input id="template-name" type="text" />
```

---

## 7. Error Handling

### Error Categories

```typescript
// API errors
- 400 Bad Request: Validation error
- 401 Unauthorized: Not authenticated
- 403 Forbidden: No permission
- 404 Not Found: Resource not found
- 409 Conflict: Duplicate or state conflict
- 500 Server Error: Backend failure

// Client errors
- Network timeout
- File upload failure
- Duplicate submission

// Recovery strategies
- Show user-friendly error messages
- Preserve form data on error
- Provide retry mechanism
- Log errors for debugging
```

### Error Display

```typescript
{error && (
  <Alert variant="destructive">
    <AlertCircle className="h-4 w-4" />
    <AlertDescription>
      {error.message}
    </AlertDescription>
    <Button onClick={() => refetch()}>
      Retry
    </Button>
  </Alert>
)}
```

---

## 8. Performance Metrics

### Target Benchmarks

- Template list load: < 500ms
- Template creation form render: < 200ms
- Report generation status check: 3-second polls
- Evidence image lazy load: < 200ms
- Virtual scroll list with 1000 items: < 60fps

### Monitoring

```typescript
// Use performance API
performance.mark('template-load-start')
// ... load templates
performance.mark('template-load-end')
performance.measure('template-load')
```

---

## 9. Testing Strategy

### Unit Test Examples

```typescript
// Template component test
describe('TemplateCreateForm', () => {
  it('should validate required fields', () => {
    // Test validation logic
  })
  
  it('should prevent duplicate submissions', () => {
    // Test 5-second throttle
  })
  
  it('should display backend errors', () => {
    // Test error message display
  })
})

// Hook test
describe('useCreateTemplate', () => {
  it('should call createTemplate API', async () => {
    // Mock service and test hook
  })
})
```

### Integration Test Examples

```typescript
// E2E test
describe('Template Application Workflow', () => {
  it('should create activity from template', async () => {
    // Select template
    // Confirm application
    // Verify activity created
  })
})
```

---

## 10. Security & Permissions

### Authorization Checks

```typescript
// At component level
if (user?.role !== 'admin') {
  return <AccessDenied />
}

// At API level
POST /templates → admin only
PATCH /templates/:id → admin only
DELETE /templates/:id → admin only
POST /reports/generate → admin only

// Error handling
catch (error) {
  if (error.status === 403) {
    // Handle permission denied gracefully
    return <PermissionDenied message="You don't have permission to access this." />
  }
}
```

### Sensitive Information

- Don't expose database IDs in error messages
- Sanitize error messages before display
- Log detailed errors server-side only

---

## Summary

Milestone 17 completes the activity management system with template management and reporting capabilities, while ensuring accessibility compliance and comprehensive testing. The architecture prioritizes performance through lazy loading and caching, maintains security through proper authorization, and provides excellent UX with robust error handling.

---

**Document Version**: 1.0  
**Status**: ✅ Ready for Implementation  
**Last Updated**: August 2, 2026

