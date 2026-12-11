import { useMutation } from '@tanstack/react-query'
import { authService } from '@/services/auth-service'
import type { ApiError } from '@/types/api'
import type { LoginRequest, LoginResponse } from '@/types/auth'

/**
 * Login mutation. Wraps authService.login; the calling component decides what
 * to do on success (persist session via AuthContext + redirect).
 */
export function useLogin() {
  return useMutation<LoginResponse, ApiError, LoginRequest>({
    mutationFn: (values) => authService.login(values),
  })
}
