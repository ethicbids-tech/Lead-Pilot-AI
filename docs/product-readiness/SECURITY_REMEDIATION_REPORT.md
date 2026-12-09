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

### B. Atomic Refresh-Token Rotation, Logout Revocation & Fail-Closed Production Policy (`SEC-04` — **FIXED**)
- Added unique `jti` claims (`uuid4()`) to access and refresh JWTs (`backend/app/core/security.py`).
- Added `backend/app/core/token_store.py` with **atomic** `consume_refresh_token(jti, exp_ts)` (`SET ... NX EX` on Redis; single-event-loop atomic check-and-set in memory). Concurrent replay of the same refresh token (`5` simultaneous requests) results in `1` `200 OK` and `4` `401 Unauthorized`.
- `POST /api/v1/auth/logout` revokes active access/refresh `jti`s and clears all auth/CSRF cookies.
- **Explicit Production Redis Failure Policy (`REDIS_FAIL_CLOSED_IN_PRODUCTION=True`):** When `ENVIRONMENT=production` and Redis is unreachable, `token_store.py` fails closed (`401`), whereas dev/test/staging logs a non-distributed in-memory fallback warning.

### C. Redis-Backed Distributed Rate Limiting (`SEC-05` — **FIXED**)
- Added `redis==6.4.0` to `backend/requirements.txt` and implemented `is_rate_limited_async` in `backend/app/core/rate_limit.py` using Redis sorted-set sliding windows (`ZREMRANGEBYSCORE`, `ZCARD`, `ZADD`, `EXPIRE`) across shared application instances.
- **Explicit Production Redis Failure Policy:** Fails closed with `503 Service Unavailable` when `ENVIRONMENT=production` and Redis is unavailable; falls back to the in-memory sliding window with an explicit warning in non-production environments.

### D. Production npm Advisories (`SEC-06` — **OPEN / RESIDUAL RISK**)
- `npm audit --omit=dev` reports `3` advisories (`1` moderate, `2` high): `postcss <=8.5.22`, `next` (`15.5.29`), and `zod <4.6.6` (`3.25.76`). All require breaking major upgrades (`next@16.5.1`, `zod@4.6.7`) and are intentionally deferred per the non-breaking upgrade policy.
