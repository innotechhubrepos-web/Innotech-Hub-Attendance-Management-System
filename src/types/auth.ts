/**
 * Auth-related types mirroring `API_contract.md` (Authentication section).
 *
 * Role values: the API examples return lowercase (`"role": "admin"`), while the
 * DB schema stores uppercase. The frontend normalizes to lowercase on ingest
 * (see AuthContext) so comparisons are stable regardless of backend casing.
 */
export type UserRole = 'admin' | 'member'

export interface User {
  id: string
  full_name: string
  email: string
  role: UserRole
}

export interface LoginRequest {
  email: string
  password: string
}

export interface LoginResponse {
  access_token: string
  token_type: string
  expires_in_minutes: number
  user: User
}
