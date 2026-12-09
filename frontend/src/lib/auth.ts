import Cookies from 'js-cookie'
import { Role } from '@/types'

const ACCESS_TOKEN_KEY = 'leadpilot_access_token'
const REFRESH_TOKEN_KEY = 'leadpilot_refresh_token'
const SESSION_META_KEY = 'leadpilot_session_meta'
const CSRF_COOKIE_NAME = 'leadpilot_csrf_token'

export const ROLE_DISPLAY_NAMES: Record<Role, string> = {
  super_admin: 'Super Admin',
  owner: 'Owner',
  admission_manager: 'Admission Manager',
  counsellor: 'Counsellor',
  auditor: 'Auditor',
  viewer: 'Viewer',
}

export function getCsrfToken(): string | undefined {
  return Cookies.get(CSRF_COOKIE_NAME)
}

export function storeTokens(accessToken: string, _refreshToken?: string): void {
  // JWTs are stored exclusively in backend-issued HttpOnly cookies.
  // Keep only non-sensitive display claims in sessionStorage for UI role/navigation state.
  const payload = parseJwt(accessToken)
  if (typeof window !== 'undefined') {
    // Scrub any legacy JS-accessible tokens if present
    Cookies.remove(ACCESS_TOKEN_KEY)
    Cookies.remove(REFRESH_TOKEN_KEY)
    localStorage.removeItem(ACCESS_TOKEN_KEY)
    localStorage.removeItem(REFRESH_TOKEN_KEY)

    if (payload) {
      const meta = {
        userId: payload.sub,
        orgId: payload.org,
        role: payload.role,
        email: payload.email,
        exp: payload.exp,
      }
      sessionStorage.setItem(SESSION_META_KEY, JSON.stringify(meta))
    }
  }
}

export function getStoredTokens(): { accessToken?: string; refreshToken?: string } {
  // Raw JWTs are HttpOnly and intentionally inaccessible to JavaScript.
  return {}
}

export function clearTokens(): void {
  Cookies.remove(ACCESS_TOKEN_KEY)
  Cookies.remove(REFRESH_TOKEN_KEY)
  if (typeof window !== 'undefined') {
    localStorage.removeItem(ACCESS_TOKEN_KEY)
    localStorage.removeItem(REFRESH_TOKEN_KEY)
    sessionStorage.removeItem(SESSION_META_KEY)
  }
}

export function parseJwt(token: string): Record<string, any> | null {
  try {
    const base64Url = token.split('.')[1]
    const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/')
    const jsonPayload = decodeURIComponent(
      atob(base64)
        .split('')
        .map((c) => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
        .join('')
    )
    return JSON.parse(jsonPayload)
  } catch {
    return null
  }
}

export function getCurrentUserClaims(): {
  userId?: string
  orgId?: string
  role?: Role
  email?: string
  exp?: number
} | null {
  if (typeof window === 'undefined') return null
  const raw = sessionStorage.getItem(SESSION_META_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw)
  } catch {
    return null
  }
}

export function getCurrentUser(): {
  userId?: string
  orgId?: string
  orgName?: string
  name?: string
  role?: Role
  email?: string
} | null {
  const claims = getCurrentUserClaims()
  if (!claims) return null
  return {
    userId: claims.userId,
    orgId: claims.orgId,
    orgName: 'Your Organisation',
    name: claims.email ? claims.email.split('@')[0] : 'User',
    role: claims.role,
    email: claims.email,
  }
}

export function isAuthenticated(): boolean {
  const claims = getCurrentUserClaims()
  if (!claims || !claims.exp) return false
  return claims.exp * 1000 > Date.now()
}
