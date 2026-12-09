# LeadPilot AI — Updated Staging Deployment Report (Free-Tier Stack)

**Date:** 2026-12-09  
**Classification:** **`LOCAL & EDGE-BUNDLE VERIFIED — CLOUD PROVISIONING INCOMPLETE`**

- **Render Free (`render.yaml`):** `plan: free`, `autoDeploy: false`, Docker `backend/Dockerfile` (`exec uvicorn`), `REDIS_URL`, `REDIS_FAIL_CLOSED_IN_PRODUCTION="true"`, `COOKIE_SAMESITE="lax"` when using the frontend same-origin `/api/v1/*` proxy. **Strictly temporary testing infrastructure, NOT production-ready.**
- **Supabase Free PG 16:** `001`–`010` (`010 (head)`) & `asyncpg`/`psycopg2` verified in GitHub Actions (`48296361072`).
- **Upstash Free Redis:** `redis==6.4.0` TLS (`rediss://...`), `SET ... NX EX`, and sliding-window pipeline verified in unit/security suite (`8/8` passed); live Upstash `rediss://` runtime **`BLOCKED`** pending cloud account setup.
- **Cloudflare Workers Free:** Isolated `frontend/wrangler.jsonc` + `frontend/open-next.config.ts` + hardened same-origin `/api/v1/*` proxy (`frontend/src/app/api/v1/[...path]/route.ts`, `8/8` Vitest tests) verified via `opennextjs-cloudflare build` + `wrangler deploy --dry-run` (`1.18 MiB` gzipped < `3 MiB` Free limit) and live **Chromium, Firefox, and WebKit** (`XB_EXIT=0`).
- **Resend Free:** `ResendEmailProvider` + persisted `Idempotency-Key` (`24/24` mocked tests); live domain `SPF`/`DKIM`/`DMARC` pending cloud account setup.
