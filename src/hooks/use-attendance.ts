import { useQuery } from '@tanstack/react-query'
import { attendanceService } from '@/services/attendance-service'
import type { AttendanceHistoryResponse } from '@/types/attendance'

/**
 * Get member's attendance history.
 * Per contract: GET /attendance/history returns bare array of AttendanceRecord[].
 */
export function useAttendanceHistory() {
  return useQuery<AttendanceHistoryResponse>({
    queryKey: ['attendanceHistory'],
    queryFn: () => attendanceService.getAttendanceHistory(),
  })
}


/**
 * Get the member's currently active session.
 * Returns session info if checked in to an open session, otherwise null.
 */
export function useCurrentSession() {
  return useQuery({
    queryKey: ['currentSession'],
    queryFn: () => attendanceService.getCurrentSession(),
    staleTime: 5000, // Relatively fresh - check-in state doesn't change often
    gcTime: 60000,
  })
}
