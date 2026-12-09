# LeadPilot AI — Phase 10 Security Remediation Report

**Date:** 2026-12-09  
**Classification:** **`SECURITY VERIFIED — STAGING BLOCKED`**

## 1. Remediated Controls

### A. HttpOnly Cookie Authentication & CSRF Protection (`SEC-04` — **FIXED**)
- **Backend (`backend/app/api/v1/auth.py`, `dependencies.py`, `config.py`):**
  - `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, and `POST /api/v1/auth/refresh` now issue:
    - `leadpilot_access_token` (`HttpOnly=True`, `Path=/`, `SameSite=COOKIE_SAMESITE` default `lax`, `Secure` auto-enabled on HTTPS/staging/production).
    - `leadpilot_refresh_token` (`HttpOnly=True`, `Path=/api/v1/auth`, `SameSite=COOKIE_SAMESITE`, `Secure` auto-enabled).
    - `leadpilot_csrf_token` (`HttpOnly=False`, `Path=/`, `secrets.token_urlsafe(32)`).
  - `get_current_user` (`dependencies.py`) accepts `Authorization: Bearer <token>` (API/automated clients) OR `leadpilot_access_token` `HttpOnly` cookie, and enforces constant-time (`hmac.compare_digest`) `X-CSRF-Token` header verification on all cookie-authenticated unsafe requests (`POST`, `PUT`, `PATCH`, `DELETE`).
- **Frontend (`frontend/src/lib/auth.ts`, `frontend/src/lib/api.ts`):**
  - Removed raw JWT persistence from `localStorage` and JS-accessible `js-cookie` (`getStoredTokens()` returns `{}`; legacy keys are scrubbed on login/logout).
  - Non-sensitive UI display claims (`userId`, `orgId`, `role`, `email`, `exp`) are kept in `sessionStorage` (`leadpilot_session_meta`).
  - `apiClient` sets `withCredentials: true` and attaches `X-CSRF-Token` on unsafe HTTP methods.

### B. Refresh-Token Rotation & Logout Revocation (`SEC-04` — **FIXED**)
- Added unique `jti` claims (`uuid.uuid4()`) to access and refresh JWTs (`backend/app/core/security.py`).
- Added `backend/app/core/token_store.py` (Redis-backed when `REDIS_URL` is set, with bounded TTL in-memory fallback).
- `POST /api/v1/auth/refresh` verifies `jti` is unrevoked, immediately revokes the consumed refresh `jti`, and issues a rotated token pair (`401` on replay).
- `POST /api/v1/auth/logout` revokes active access/refresh `jti`s and clears all auth/CSRF cookies.

### C. Redis-Backed Distributed Rate Limiting (`SEC-05` — **FIXED**)
- Added `redis==6.4.0` to `backend/requirements.txt` and implemented `is_rate_limited_async` in `backend/app/core/rate_limit.py` using Redis sorted-set sliding windows (`ZREMRANGEBYSCORE`, `ZCARD`, `ZADD`, `EXPIRE`) across shared application instances, with graceful fallback to the in-memory sliding window if `REDIS_URL` is unset or Redis is unreachable.

### D. Production npm Advisories (`SEC-06` — **OPEN / RESIDUAL RISK**)
- `npm audit --omit=dev` reports `3` advisories (`1` moderate, `2` high): `postcss <=8.5.22`, `next` (`15.5.29`), and `zod <4.6.6` (`3.25.76`). All require breaking major upgrades (`next@16.5.1`, `zod@4.6.7`) and are intentionally deferred per the non-breaking upgrade policy.
