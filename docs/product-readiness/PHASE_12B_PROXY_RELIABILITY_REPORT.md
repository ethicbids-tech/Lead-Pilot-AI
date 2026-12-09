# LeadPilot AI — Phase 12B Same-Origin Proxy Reliability Report

**Date:** 2026-12-09  
**Component:** `frontend/src/app/api/v1/[...path]/route.ts`

## 1. Hardening Implemented
Replaced implicit `next.config.ts` `rewrites()` with an explicit Next.js App Router route handler (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `OPTIONS`):
1. **Configuration fail-closed (`503`):** Returns `503 Service Unavailable` if `BACKEND_INTERNAL_URL` is unset or invalid.
2. **SSRF & path traversal protection (`400`):** Rejects `..`, `\`, `@`, and `:` in path segments, normalizes slashes, and pins the upstream origin to `BACKEND_INTERNAL_URL`.
3. **Request size limit (`413`):** Enforces a `6 MiB` maximum request body size (`Content-Length` pre-check + actual body byte check).
4. **Bounded upstream timeout (`504`):** Aborts hung upstream connections after `15,000 ms` via `AbortController`.
5. **Sanitized upstream error (`502`):** Logs server-side error without exposing internal backend hostnames/URLs to browser callers.
6. **Header & cookie fidelity:** Forwards `Cookie`, `Authorization`, `X-CSRF-Token`, `Content-Type`, and `Accept`, and preserves multiple `Set-Cookie` headers via `headers.getSetCookie()`.
7. **204/205/304 null-body fix:** Returns `new NextResponse(null, { status })` for bodyless HTTP statuses (`204 No Content`, `205`, `304`), fixing a real `TypeError` (`502`) observed on `DELETE` and `POST /api/v1/auth/logout`.

## 2. Automated Verification (`VITEST_EXIT=0`)
- **`frontend/src/__tests__/proxy.test.ts` (8/8 passed):**
  1. Returns `503` when `BACKEND_INTERNAL_URL` is missing.
  2. Returns `400` on SSRF/traversal segments (`@evil.com`, `..`).
  3. Returns `502` without leaking `BACKEND_INTERNAL_URL` on upstream error.
  4. Returns `504` on `AbortError` timeout.
  5. Returns `413` when `Content-Length` exceeds `6 MiB`.
  6. Forwards query parameters, `Cookie`, `X-CSRF-Token`, and multi-value `Set-Cookie`.
  7. Passes through upstream `4xx` responses untouched.
  8. Handles `204 No Content` with `null` body cleanly.
- Verified end-to-end across **Chromium**, **Firefox**, and **WebKit** (`XB_EXIT=0`).
