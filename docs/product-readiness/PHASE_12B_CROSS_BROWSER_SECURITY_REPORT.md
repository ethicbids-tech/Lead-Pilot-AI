# LeadPilot AI — Phase 12B Cross-Browser Security Report

**Date:** 2026-12-09  
**Scope:** Real browser verification of `HttpOnly` cookies, `SameSite=Lax`, CSRF double-submit protection, same-origin `/api/v1/*` proxy, refresh-token rotation, concurrent replay prevention, and logout revocation across **Chromium**, **Firefox**, and **WebKit**.

## 1. Test Environment
- **Backend:** FastAPI (`uvicorn app.main:app --host 127.0.0.1 --port 8005`, `ENVIRONMENT=testing`, SQLite local DB)
- **Frontend:** Next.js `15.5.29` production server (`next start -p 3005 -H 127.0.0.1`, `NEXT_PUBLIC_USE_SAME_ORIGIN_PROXY=true`, `BACKEND_INTERNAL_URL=http://127.0.0.1:8005`)
- **Playwright Engines:**
  - Chromium (`chrome.exe`)
  - Firefox (`firefox-1572`)
  - WebKit (`webkit-2388`)

## 2. Results Matrix (`XB_EXIT=0`)

| Scenario | Chromium | Firefox | WebKit |
| --- | --- | --- | --- |
| Registration, login & `/dashboard` redirect | PASS | PASS | PASS |
| Authenticated navigation (`/leads`) + reload | PASS | PASS | PASS |
| `HttpOnly` access & refresh cookies hidden from `document.cookie` & Web Storage | PASS | PASS | PASS |
| Authoritative `Set-Cookie` (`HttpOnly`, `SameSite=lax`, `Path=/` & `Path=/api/v1/auth`) | PASS | PASS | PASS |
| CSRF rejection (`POST` no-CSRF, `POST` bad-CSRF, `PATCH` no-CSRF, `DELETE` no-CSRF → `403`) | PASS | PASS | PASS |
| Valid CSRF across `POST` (`201`), `PATCH` (`200`), `DELETE` (`204`) | PASS | PASS | PASS |
| Same-origin proxy query forwarding (`?search=...`) & SSRF block (`@evil.com` → `400`) | PASS | PASS | PASS |
| Refresh-token rotation (`POST /api/v1/auth/refresh` → `200`) | PASS | PASS | PASS |
| Concurrent 3-way refresh replay (`[200, 401, 401]`) | PASS | PASS | PASS |
| Logout revocation (`POST /api/v1/auth/logout` → `204`, subsequent `/leads` → `401`) | PASS | PASS | PASS |

## 3. Engine-Specific Findings
1. **WebKit Windows `context.cookies()` quirk over HTTP `127.0.0.1`:** Playwright WebKit's Windows cookie jar reported `sameSite: "None"` in `context.cookies()` on plain HTTP `127.0.0.1`, even though the authoritative HTTP `Set-Cookie` response headers explicitly contained `SameSite=lax`, `HttpOnly`, and `Path=/` (`Path=/api/v1/auth` for refresh).
2. **WebKit response-body / cookie-jar synchronization:** After `fetch('/api/v1/auth/refresh')` rotates `leadpilot_csrf_token`, WebKit requires awaiting the response body (`.text()` / `.json()`) before `document.cookie` reflects the rotated CSRF cookie for immediate follow-up `fetch()` calls. Production `api.ts` already awaits response parsing on refresh.
3. **Auth IP rate limiter verification:** Running consecutive browser suites under `ENVIRONMENT=development` triggered the real `10 req/60s` auth rate limiter (`429`), confirming active brute-force protection; `ENVIRONMENT=testing` was used for the multi-browser run.
