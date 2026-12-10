# LeadPilot AI — Phase 32 Complete Staging Acceptance Report

**Date:** 2026-12-10  
**Final Classification:** **`STAGING BLOCKED`**  
**Actual Cost:** **`$0 / ₹0`**

---

## 1. Executive Deployment Status
- **Cloudflare Workers Free Frontend:** **DEPLOYED & LIVE** at `https://leadpilot-ai-staging-frontend.ethicbids-technologies.workers.dev` (Version ID `25b33ea0-1a54-4495-a27e-7a16b9145f62`, `1.17 MiB` gzipped < `3 MiB` limit). `/`, `/login`, and `/register` return `HTTP 200`; `/api/v1/health` returns `HTTP 503` (`{"detail":"Backend proxy not configured"}`) because `BACKEND_INTERNAL_URL` is unset.
- **Render Free Backend:** **BLOCKED** (not yet connected/deployed via `https://dashboard.render.com`; `RENDER_API_KEY=NOT_SET`).
- **Supabase Free PG 16 (`pvrzuiveizyiughmxobz`):** **BLOCKED** (live DB credentials not configured; `supabase_mcp` OAuth fails upstream with `Unrecognized client_id`; Alembic `010 (head)` verified in Docker PG 16 CI).
- **Upstash Free Redis (`allowed-jaguar-214059.upstash.io:6379`):** **WORKSTATION-VERIFIED / HOSTED RENDER PENDING** (`PING=True`, `1/5` concurrent replay winner, `10` allowed / `2` blocked rate limiting verified from workstation; Render-hosted verification blocked until Render is deployed).

## 2. Git & CI Baseline
- **Baseline Commit:** `fb5b58de121e7b668f6e9b6e0cdbba9ef0c1ebcf` (`HEAD == origin/master`)
- **Latest CI Run (`48605486596`):** All 3 jobs passed (`Backend Tests & Migrations` `1m7s`, `Frontend Type-Check, Test, Lint & Build` `42s`, `Docker Build & PostgreSQL 16 Runtime Acceptance` `1m48s`).

## 3. Cloudflare Frontend Details
- **Worker:** `leadpilot-ai-staging-frontend` (`ac91c7741bf2dc58c3384040121dfdb2`)
- **URL:** `https://leadpilot-ai-staging-frontend.ethicbids-technologies.workers.dev`
- **Version ID:** `25b33ea0-1a54-4495-a27e-7a16b9145f62`
- **Bundle Size:** `5796.53 KiB` raw / `1194.19 KiB` (`1.17 MiB`) gzip (`38.9%` of `3 MiB` Free limit; `27 ms` startup)
- **Worker Secrets (`npx wrangler secret list`):** `[]` (`BACKEND_INTERNAL_URL` pending Render URL)

## 4. Render Backend Details
- **Blueprint:** [render.yaml](file:///e:/ethic%20ai/render.yaml) (`plan: free`, `region: singapore`, `runtime: docker`, `EMAIL_PROVIDER=console`, `COOKIE_SAMESITE=lax`)
- **Deployed URL:** None (**BLOCKED**)

## 5. Supabase Database & Migrations
- **Project:** `pvrzuiveizyiughmxobz` (South Asia / Mumbai `ap-south-1`, Free)
- **Repository Head:** `010 (head)` (`001`–`010` verified in Docker PG 16 CI)
- **Live Migration Status:** **NOT RUN / BLOCKED**

## 6. Upstash Hosted Connectivity
- **Workstation (`rediss://`):** `APP_REDIS_PING=True`, `consume_refresh_token` `1/5` winner, `is_rate_limited_async` `10` allowed / `2` blocked.
- **Render-Hosted:** **NOT RUN / BLOCKED**

## 7. Authentication, Tenant Isolation & Core Workflows (Hosted)
- **Hosted Authentication:** **NOT RUN / BLOCKED** (no backend connected to `/api/v1/*`)
- **Hosted Tenant Isolation & RBAC:** **NOT RUN / BLOCKED**
- **Hosted Core Workflows:** **NOT RUN / BLOCKED**

## 8. Security Findings & Unresolved Vulnerabilities
- **Backend (`pip-audit -r requirements.txt`):** `0` known vulnerabilities (`PyJWT[crypto]==2.15.1` replaced `python-jose` & `ecdsa`; `134/134` backend tests pass).
- **Frontend (`npm audit --omit=dev`):** `3` advisories (`0` critical, `2` high, `1` moderate) — `postcss@8.4.31` (nested in `next@15.5.29`), `next@15.5.29`, `zod@3.25.76` (deferred major upgrades `next@16.5.1`, `zod@4.6.7`).
- **Secrets Hygiene:** `0` secrets in client bundles or tracked files; `.snapshots/`, `.agents/`, `skills-lock.json`, and `.env*` local files excluded from commits.

## 9. Logs & Failure Analysis
- Cloudflare Worker `/api/v1/health` returned `HTTP 503` (`{"detail":"Backend proxy not configured"}`) as designed when `BACKEND_INTERNAL_URL` is unset.
- No application runtime errors observed on static/SSR routes (`/`, `/login`, `/register` all `HTTP 200`).

## 10. Free-Tier Limits & Operational Risks
- **Cloudflare Workers Free:** `3 MiB` gzip script, `10 ms` CPU/request, `100k` req/day.
- **Render Free:** `512 MB` RAM, sleeps after 15m inactivity (30–60s cold starts), ephemeral FS.
- **Supabase Free:** `500 MB` DB, pauses after 7d inactivity, no automatic PITR backups.
- **Upstash Free:** `250 MB` storage, `500K` commands/month.
- **Resend:** Optional; `EMAIL_PROVIDER=console` active by default.

## 11. Remaining Manual Account Actions Required
1. **Render Free Blueprint (`https://dashboard.render.com`):** **New → Blueprint** → connect `ethicbids-tech/Lead-Pilot-AI` (`master`, `render.yaml`, **Free**, **Singapore**) and enter `DATABASE_URL`, `DATABASE_URL_SYNC` (`pvrzuiveizyiughmxobz`), `REDIS_URL` (`rediss://...`), `CORS_ORIGINS=https://leadpilot-ai-staging-frontend.ethicbids-technologies.workers.dev`, and `FRONTEND_URL=https://leadpilot-ai-staging-frontend.ethicbids-technologies.workers.dev`.
2. **Supabase Migrations (`001`–`010`):** Run `python -m alembic upgrade head` against `pvrzuiveizyiughmxobz`.
3. **Wire Cloudflare Worker Secret:** Once Render URL is live, run `npx wrangler secret put BACKEND_INTERNAL_URL` in `frontend/` and execute hosted acceptance.
