# LeadPilot AI — Updated Staging Deployment Report (Free-Tier Stack)

**Date:** 2026-12-09  
**Classification:** **`CLOUD PROVISIONING INCOMPLETE`**

- **Render Free (`render.yaml`):** `plan: free`, `autoDeploy: false`, Docker `backend/Dockerfile` (`exec uvicorn`), `REDIS_URL`, `REDIS_FAIL_CLOSED_IN_PRODUCTION="true"`, `COOKIE_SAMESITE="none"` (or `"lax"` when using the frontend same-origin `/api/v1/*` proxy). **Strictly temporary testing infrastructure, NOT production-ready.**
- **Supabase Free PG 16:** `001`–`010` (`010 (head)`) & `asyncpg`/`psycopg2` verified locally and in GitHub Actions (`48296361072`).
- **Upstash Free Redis:** `redis==6.4.0` TLS (`rediss://...`), `SET ... NX EX`, and sliding-window pipeline verified (`REDIS_TLS_CLIENT_OK= Redis True True`).
- **Cloudflare Workers Free:** Isolated `frontend/wrangler.jsonc` + same-origin `/api/v1/*` proxy (`frontend/next.config.ts`, `api.ts`) verified in live Chromium (`PW_COOKIE_EXIT=0`).
- **Resend Free:** `ResendEmailProvider` + persisted `Idempotency-Key` (`24/24` mocked tests); live domain `SPF`/`DKIM`/`DMARC` pending cloud account setup.
