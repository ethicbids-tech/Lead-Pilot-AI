# LeadPilot AI — Browser E2E Verification Report (Playwright + Chromium)

**Date:** 2026-12-09  
**Browser:** Headless Google Chrome via `@playwright/test` (`1440x900`)  
**Servers:** Live `uvicorn app.main:app` (`127.0.0.1:8000`) + Live `next start` (`127.0.0.1:3000`, Next.js `15.5.29`)  
**Database:** Disposable local `aiosqlite` seeded via `seed_demo.py` (`AI_PROVIDER=mock`, `EMAIL_PROVIDER=console`)  
**Result:** **PASS** (`PW_EXIT=0`, `9/9` journeys passed including Journey D CSV import/export, `0` page errors, `0` failed API requests)

---

## 1. Defects Found & Fixed During Browser E2E
1. **React Hydration Error `#418` (`frontend/src/components/layout/shell.tsx`):** `Shell` read `getCurrentUser()` (from cookies/`localStorage`) synchronously during initial render, causing SSR (`"User"` / `"viewer"`) vs client (`pw_admin` / `"Owner"`) hydration mismatches across all dashboard pages. Fixed by deferring `getCurrentUser()` into `useEffect`. Verified `pageErrors: []`.
2. **CORS Headers Missing on Middleware `429` (`backend/app/main.py`):** `CORSMiddleware` was registered before `@app.middleware("http")` decorators, causing `rate_limit_middleware` `429` responses to bypass `CORSMiddleware`. Moved `app.add_middleware(CORSMiddleware, ...)` after `@app.middleware` decorators so `CORSMiddleware` wraps outermost.
3. **Playwright Script Subprocess Pipe Blocking (Test Runner):** Redirected spawned server `stdio` to `'ignore'` and enforced bounded timeouts (`30s` nav, `15s` action/API, `60s` step, `5m` suite).

## 2. Executed Browser Journeys

| Journey | Status | Duration | Notes |
| --- | --- | --- | --- |
| Journey A: Register synthetic org & dashboard | **PASS** | `1685ms` | Registered `Playwright Tech Institute`, verified `/dashboard` |
| Journey B: Team management & invitation | **PASS** | `2678ms` | Invited `pw_counsellor@synth.edu` via UI modal |
| Journey C: Lead creation & search | **PASS** | `3960ms` | Created `Aarav` via modal, searched & verified in `/leads` |
| Journey D: CSV import, duplicate check & export | **PASS** | `3493ms` | Imported `synthetic_leads.csv` (`=CMD\|calc` + duplicate `CsvStudent`), verified `Imported` & `Skipped (Dup)` counts, exported CSV on `/settings` & confirmed `'=CMD\|calc` formula sanitization |
| Journey E: Follow-ups page load | **PASS** | `843ms` | Verified `/follow-ups` rendered cleanly |
| Journey F: Recovery Intelligence page load | **PASS** | `856ms` | Verified `/recovery` rendered cleanly |
| Journey G: AI Assistant page load | **PASS** | `858ms` | Verified `/ai-assistant` rendered cleanly |
| Journey H & I: Reports & Settings pages | **PASS** | `1920ms` | Verified `/reports` & org name in `/settings` |
| Journey J: Logout & seeded org tenant isolation | **PASS** | `1659ms` | Signed out, logged in as `director@apex.demo`, verified `Karthik` visible and `Aarav` isolated |

*Note:* `consoleErrors` contained only a single non-blocking `404` asset/route prefetch on `/register`; `pageErrors` and `failedRequests` were both empty (`[]`).
