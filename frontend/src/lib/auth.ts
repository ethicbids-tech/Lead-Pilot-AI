import Cookies from 'js-cookie'
import { Role } from '@/types'

const ACCESS_TOKEN_KEY = 'leadpilot_access_token'
const REFRESH_TOKEN_KEY = 'leadpilot_refresh_token'

export const ROLE_DISPLAY_NAMES: Record<Role, string> = {
  super_admin: 'Super Admin',
  owner: 'Owner',
  admission_manager: 'Admission Manager',
  counsellor: 'Counsellor',
  auditor: 'Auditor',
  viewer: 'Viewer',
}

export function storeTokens(accessToken: string, refreshToken: string): void {
  const isHttps = typeof window !== 'undefined' && window.location.protocol === 'https:'
  Cookies.set(ACCESS_TOKEN_KEY, accessToken, { secure: isHttps, sameSite: 'lax', expires: 1 })
  Cookies.set(REFRESH_TOKEN_KEY, refreshToken, { secure: isHttps, sameSite: 'lax', expires: 7 })
  if (typeof window !== 'undefined') {
    localStorage.setItem(ACCESS_TOKEN_KEY, accessToken)
    localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken)
  }
}

export function getStoredTokens(): { accessToken?: string; refreshToken?: string } {
  let accessToken = Cookies.get(ACCESS_TOKEN_KEY)
  let refreshToken = Cookies.get(REFRESH_TOKEN_KEY)

  if (!accessToken && typeof window !== 'undefined') {
    accessToken = localStorage.getItem(ACCESS_TOKEN_KEY) || undefined
    refreshToken = localStorage.getItem(REFRESH_TOKEN_KEY) || undefined
  }

  return { accessToken, refreshToken }
}

export function clearTokens(): void {
  Cookies.remove(ACCESS_TOKEN_KEY)
  Cookies.remove(REFRESH_TOKEN_KEY)
  if (typeof window !== 'undefined') {
    localStorage.removeItem(ACCESS_TOKEN_KEY)
    localStorage.removeItem(REFRESH_TOKEN_KEY)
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
} | null {
  const { accessToken } = getStoredTokens()
  if (!accessToken) return null
  const payload = parseJwt(accessToken)
  if (!payload) return null
  return {
    userId: payload.sub,
    orgId: payload.org,
    role: payload.role as Role,
    email: payload.email,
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
  const { accessToken } = getStoredTokens()
  if (!accessToken) return false
  const payload = parseJwt(accessToken)
  if (!payload || !payload.exp) return false
  return payload.exp * 1000 > Date.now()
}
