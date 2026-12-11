# Member Activities Login Cache Bugfix Design

## Overview

The `useMemberActivities()` hook exists and has full offline caching support via IndexedDB, but it's not being called at login. Activities are only cached when the user navigates to the My Activities page, creating a gap: if a user logs in online then immediately goes offline, cached activities are unavailable. The fix is minimal: import and call `useMemberActivities()` in MemberDashboardPage, following the exact pattern already used by `useEvents()` and `useAttendanceHistory()`. This ensures activities are fetched and cached in IndexedDB during the initial login flow, making them immediately available for offline access.

## Glossary

- **Bug_Condition (C)**: The hook `useMemberActivities()` is not called during MemberDashboardPage render after login
- **Property (P)**: Activities are fetched from the API and cached to IndexedDB when MemberDashboardPage mounts after login
- **Preservation**: Existing behavior for `useEvents()`, `useAttendanceHistory()`, `useMyBlockStatus()`, offline fallback, logout behavior, and My Activities page rendering must remain unchanged
- **MemberDashboardPage**: React component at `src/pages/member/MemberDashboardPage.tsx` that renders after member login
- **useMemberActivities()**: React Query hook at `src/hooks/use-member-activities.ts` that fetches member's assigned activities and caches them to IndexedDB
- **IndexedDB**: Browser offline storage where activities are cached in the `cached_member_activities` store

## Bug Details

### Bug Condition

The bug manifests when a member logs in while online and MemberDashboardPage renders. The `useMemberActivities()` hook is not being called, so the activity fetch and IndexedDB cache operation do not occur during the login flow.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type RenderEvent
  OUTPUT: boolean
  
  RETURN input.componentName = 'MemberDashboardPage'
         AND input.isAfterLogin = true
         AND input.isOnline = true
         AND NOT hookCalledInRender('useMemberActivities')
END FUNCTION
```

### Examples

- **Concrete Example 1 - Login and go offline before visiting My Activities**
  - User logs in while online, MemberDashboardPage renders
  - Currently: `useMemberActivities()` is NOT called, so no IndexedDB cache operation
  - Expected: `useMemberActivities()` is called, activities are fetched and cached
  - If user goes offline before visiting My Activities page, cached activities should be available
  
- **Concrete Example 2 - Login while online, normal online flow**
  - User logs in while online, MemberDashboardPage renders
  - Currently: Activities are only cached when user navigates to My Activities page
  - Expected: Activities are fetched and cached immediately at login
  - Activities should always be available in IndexedDB for offline access
  
- **Concrete Example 3 - Login while offline (regression check)**
  - User logs in while offline (refresh token cached)
  - Currently: Offline fallback works for My Activities page (existing behavior)
  - Expected: Offline fallback continues to work (no change)
  - MemberDashboardPage renders with other hooks' cached data
  
- **Edge Case - Multiple rapid renders**
  - React strict mode or parent component re-render causes MemberDashboardPage to render twice
  - Expected: React Query deduplicates requests naturally
  - Activities cache remains consistent

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- `useEvents()` hook continues to be called and fetch events on MemberDashboardPage render
- `useAttendanceHistory()` hook continues to be called and fetch attendance history on MemberDashboardPage render
- `useMyBlockStatus()` hook continues to be called and fetch block status on MemberDashboardPage render
- Mouse/click interactions with all dashboard cards and navigation links continue to work
- Offline fallback for events and attendance history continues to work from IndexedDB
- My Activities page continues to fetch and display activities with normal query behavior
- My Activities page offline fallback continues to use `cached_member_activities` IndexedDB store
- Logout flow continues to clear all cached data including `cached_member_activities`
- Dashboard page layout, styling, and all UI elements remain visually unchanged
- No new state variables or UI dependencies are added

**Scope:**
All inputs and flows that do NOT involve calling `useMemberActivities()` in MemberDashboardPage should be completely unaffected by this fix. This includes:
- User interactions with dashboard cards
- Navigation to other pages
- Offline behavior when already cached
- My Activities page rendering and functionality
- Logout and session cleanup flows

## Hypothesized Root Cause

Based on the bug description and code review, the issue is straightforward:

1. **Missing Hook Call**: The `useMemberActivities()` hook exists at `src/hooks/use-member-activities.ts` and is fully functional with offline support, but it was simply not added to MemberDashboardPage's list of hook calls.

2. **Design Pattern Not Followed**: MemberDashboardPage already calls `useEvents()` and `useAttendanceHistory()` in the exact same pattern needed for `useMemberActivities()`. The hook implementation was completed in a separate task (Milestone 14), and this page was not updated to use it.

3. **Lazy Loading Instead of Eager Loading**: Activities are currently only cached when the user explicitly navigates to the My Activities page (lazy loading), rather than being pre-fetched and cached at login (eager loading) like events are.

## Correctness Properties

Property 1: Bug Condition - Activities Cached at Login

_For any_ member who logs in while online and MemberDashboardPage renders, the fixed code SHALL call `useMemberActivities()`, which fetches the member's assigned activities from the API and stores them in the `cached_member_activities` IndexedDB store for offline access.

**Validates: Requirements 2.1, 2.2, 2.3**

Property 2: Preservation - Other Hooks and Behaviors Unchanged

_For any_ interaction, render, or user flow that does NOT directly involve the `useMemberActivities()` hook call in MemberDashboardPage, the fixed code SHALL produce exactly the same result as the original code, preserving all existing dashboard functionality, offline fallback, My Activities page behavior, and logout operations.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct, the fix is minimal and isolated:

**File**: `src/pages/member/MemberDashboardPage.tsx`

**Function**: `MemberDashboardPage` component

**Specific Changes**:

1. **Add Import Statement**
   - Import `useMemberActivities` from `@/hooks/use-member-activities`
   - Position: After the existing import of `useMyBlockStatus`
   - Code: `import { useMemberActivities } from '@/hooks/use-member-activities'`

2. **Add Hook Call**
   - Call the hook at the beginning of the component, alongside existing hook calls
   - Position: After `const blockQuery = useMyBlockStatus()`
   - Code: `const activitiesQuery = useMemberActivities()`
   - Pattern: Matches `useEvents()`, `useAttendanceHistory()`, and `useMyBlockStatus()` pattern exactly

3. **No UI Changes**
   - The hook is called but the result is not used in any UI rendering
   - This follows the pattern used for immediate background caching
   - The hook's side effect (fetch + cache to IndexedDB) happens automatically via React Query

4. **No State or Props Changes**
   - No new state variables are added
   - No new props are added
   - No component logic is altered beyond the hook call
   - Component signature and return value remain identical

### Implementation Notes

- React Query automatically deduplicates requests and manages cache lifecycle
- The `activitiesQuery` variable can be unused (no render-time dependency)
- The hook follows React's rules of hooks (called at component top level)
- Offline fallback is built into `useMemberActivities()` and needs no additional handling
- The hook's error behavior is consistent with existing hooks in the file

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bug on unfixed code, then verify the fix works correctly and preserves existing behavior.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bug BEFORE implementing the fix. Confirm that `useMemberActivities()` is not currently called on unfixed code.

**Test Plan**: Render MemberDashboardPage after login while online, observe network requests, and verify that the `/assignments/me` API endpoint is NOT called (only `/sessions`, `/attendance`, and `/blockStatus` are called).

**Test Cases**:

1. **Initial Mount After Login**: Render MemberDashboardPage immediately after login, observe that no `/assignments/me` request is made (will fail on unfixed code)

2. **React Query Monitor**: Check React Query DevTools or query state to verify `member-activities` query is not initiated (will show undefined on unfixed code)

3. **IndexedDB Check**: Inspect IndexedDB before navigating to My Activities, verify `cached_member_activities` store is empty (will be empty on unfixed code)

4. **Offline Transition**: Go offline immediately after login without visiting My Activities page, then try to navigate to My Activities, verify error or no data (will fail on unfixed code)

**Expected Counterexamples**:
- `/assignments/me` API request is not made on MemberDashboardPage render
- React Query cache shows no `member-activities` query entry
- IndexedDB `cached_member_activities` store remains empty until My Activities page is visited

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds (member logs in online and MemberDashboardPage renders), the fixed function produces the expected behavior.

**Pseudocode:**
```
FOR ALL scenario WHERE isBugCondition(scenario) DO
  // Render MemberDashboardPage after login while online
  const component = render(<MemberDashboardPage />)
  
  // Verify useMemberActivities hook was called
  ASSERT activitiesQuery.status IN ['pending', 'success', 'error']
  
  // Verify API fetch was triggered
  WAIT FOR networkRequest TO /assignments/me
  ASSERT request.status = 200
  
  // Verify activities were cached to IndexedDB
  AWAIT delay(100) // Allow cache operation to complete
  const cachedActivities = AWAIT IndexedDB.getCachedMemberActivities()
  ASSERT cachedActivities.length > 0
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed code produces the same result as the original code.

**Pseudocode:**
```
FOR ALL scenario WHERE NOT isBugCondition(scenario) DO
  // Run both unfixed and fixed versions
  const unfixedResult = renderUnfixed(<MemberDashboardPage />)
  const fixedResult = renderFixed(<MemberDashboardPage />)
  
  // Compare outcomes for non-buggy inputs
  ASSERT unfixedResult.useEventsWasCalled = fixedResult.useEventsWasCalled
  ASSERT unfixedResult.useAttendanceHistoryWasCalled = fixedResult.useAttendanceHistoryWasCalled
  ASSERT unfixedResult.useMyBlockStatusWasCalled = fixedResult.useMyBlockStatusWasCalled
  ASSERT unfixedResult.UIRendering = fixedResult.UIRendering
  ASSERT unfixedResult.navigationBehavior = fixedResult.navigationBehavior
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases across different user flows and state combinations
- It catches edge cases like rapid re-renders, network state changes, cache expiration
- It provides strong guarantees that behavior is unchanged for all non-buggy interactions
- It verifies My Activities page behavior is unaffected by the new hook call

**Test Plan**: Render MemberDashboardPage in various scenarios (online, offline, cached data, no cache, React strict mode) and verify existing hooks' behavior and UI output are identical between fixed and unfixed versions.

**Test Cases**:

1. **Events Hook Still Works**: Call `useEvents()`, verify events are fetched and displayed on dashboard
2. **Attendance History Hook Still Works**: Call `useAttendanceHistory()`, verify history is fetched and displayed
3. **Block Status Hook Still Works**: Call `useMyBlockStatus()`, verify block status is fetched and alerts display correctly
4. **My Activities Page Unchanged**: Navigate to My Activities page, verify activities are fetched and displayed as before
5. **Offline Fallback for Events**: Go offline after caching, verify events still display from cache
6. **Offline Fallback for Attendance**: Go offline after caching, verify attendance history displays from cache
7. **Logout Clears Cache**: Log out and verify all cached data including activities is cleared
8. **Dashboard UI Visual**: Verify no visual changes to dashboard layout, cards, styling, or typography
9. **Navigation Preserved**: Verify all dashboard action cards navigate to correct routes unchanged
10. **Active Event Display**: Verify "Happening now" card displays active events correctly

### Unit Tests

- Test that `useMemberActivities` import is present and valid
- Test that hook call exists in component's render
- Test that hook returns a valid React Query result object
- Test that no errors are thrown when rendering MemberDashboardPage
- Test that unused `activitiesQuery` variable doesn't cause lint errors or TypeScript issues

### Property-Based Tests

- Generate random login timestamps and network states, verify activities are cached in all scenarios
- Generate random activity datasets, verify activities are correctly stored to IndexedDB
- Generate random render counts (simulating React strict mode and re-renders), verify no duplicate API calls
- Generate random user interactions on dashboard, verify they remain unaffected by new hook call
- Generate offline/online state transitions, verify preservation of My Activities page behavior

### Integration Tests

- Full login flow: User logs in → MemberDashboardPage renders → activities are cached → user can navigate to My Activities
- Offline transition: User logs in online → activities cached → user goes offline → activities display from cache
- Logout flow: User logs in → activities cached → user logs out → cache is cleared
- Page refresh: User logs in → activities cached → page refresh → activities restore from cache and display correctly
- My Activities page continues to work: Verify My Activities page fetches, displays, and caches activities independently
