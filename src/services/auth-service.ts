import { api } from '@/lib/api'
import { parseResponse } from '@/lib/api-validation/parse-response'
import { loginResponseSchema, userSchema } from '@/lib/api-validation/schemas/auth'
import type { LoginRequest, LoginResponse, User } from '@/types/auth'

/**
 * Auth API calls. Services own the endpoint shapes; hooks/components consume
 * these. Endpoints per API_contract.md → Authentication.
 *
 * Both responses are validated at runtime. `role` drives every authorization
 * decision in the UI, so a malformed or unexpected payload must fail loudly
 * here rather than propagate as an ambiguous permission state.
 */
export const authService = {
  /** POST /auth/login → JWT + user profile. */
  async login(payload: LoginRequest): Promise<LoginResponse> {
    const { data } = await api.post<unknown>('/auth/login', payload)
    return parseResponse(loginResponseSchema, data, 'POST /auth/login')
  },

  /** GET /me → current user profile (used to restore a session on reload). */
  async getCurrentUser(): Promise<User> {
    const { data } = await api.get<unknown>('/me')
    return parseResponse(userSchema, data, 'GET /me')
  },
}
