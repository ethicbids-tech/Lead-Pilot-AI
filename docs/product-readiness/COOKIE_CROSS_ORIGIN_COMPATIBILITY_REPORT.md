# LeadPilot AI — Cookie & Cross-Origin Browser Compatibility Report

**Date:** 2026-12-09

## 1. Architectural Decision: Same-Origin `/api/v1/*` Proxy
- **Problem with Cross-Origin Cookies:** Hosting frontend (`*.workers.dev`) and backend (`*.onrender.com`) on separate eTLD+1 domains makes `HttpOnly` cookies **third-party**. Safari/WebKit ITP, Firefox ETP, and Chromium third-party cookie restrictions block or partition `SameSite=None` third-party cookies.
- **Implemented Solution:** Added optional same-origin `/api/v1/*` rewrite proxy in [next.config.ts](file:///e:/ethic%20ai/frontend/next.config.ts) (`BACKEND_INTERNAL_URL`) and [api.ts](file:///e:/ethic%20ai/frontend/src/lib/api.ts) (`NEXT_PUBLIC_USE_SAME_ORIGIN_PROXY=true`). When enabled, browser requests hit same-origin `/api/v1/*`, keeping `leadpilot_access_token`, `leadpilot_refresh_token`, and `leadpilot_csrf_token` as **first-party `SameSite=Lax` cookies**.

## 2. Browser Verification Results
| Browser | Status | Evidence |
| --- | --- | --- |
| **Chromium (Google Chrome + Playwright `1.65.1`)** | **PASS** | Live `uvicorn` (`8006`) + `next start` (`3005`, `NEXT_PUBLIC_USE_SAME_ORIGIN_PROXY=true`): `CHROMIUM_SAME_ORIGIN_COOKIE_E2E_PASS=True` (`GET /leads`=`200`, `POST` no-CSRF=`403`, `POST` with `X-CSRF-Token`=`201`, `POST /auth/refresh`=`200`, `POST /auth/logout`=`204`). Confirmed `leadpilot_access_token` & `leadpilot_refresh_token` are `httpOnly: true` and absent from `document.cookie` and `localStorage`. (`PW_COOKIE_EXIT=0`) |
| **Firefox** | **NOT RUN** | Firefox binary not installed locally (`Test-Path` = `False`). |
| **WebKit (Safari)** | **NOT RUN** | WebKit Playwright browser not installed locally. |
