# LeadPilot AI — Updated Staging Deployment Report (Free-Tier Stack)

**Date:** 2026-12-09  
**Classification:** **`STAGING BLOCKED — EXTERNAL ACCESS REQUIRED`**

- **Render Free (`render.yaml`):** `plan: free`, `region: singapore`, `autoDeploy: false`, Docker `backend/Dockerfile`, `REDIS_FAIL_CLOSED_IN_PRODUCTION="true"`, `DB_POOL_SIZE="5"`, `DB_MAX_OVERFLOW="10"`, `DB_SSL_REQUIRE="true"`. **Strictly temporary testing infrastructure, NOT production-ready.** Live deployment **`BLOCKED`** (no Render account/key).
- **Supabase Free PG 16:** `001`–`010` (`010 (head)`) & `asyncpg`/`psycopg2` verified in GitHub Actions (`48306575836`). Live project **`BLOCKED`**.
- **Upstash Free Redis:** `redis==6.4.0` TLS (`rediss://...`), `SET ... NX EX`, and fail-closed verified (`8/8` security tests). Live Upstash DB **`BLOCKED`**.
- **Cloudflare Workers Free:** `frontend/wrangler.jsonc` + `frontend/open-next.config.ts` + hardened `/api/v1/*` proxy (`8/8` Vitest tests) verified via `opennextjs-cloudflare build` + `wrangler deploy --dry-run` (`1.18 MiB` gzipped < `3 MiB` Free limit) and Chromium/Firefox/WebKit (`XB_EXIT=0`). Live deploy **`BLOCKED`** (`wrangler` unauthenticated).
- **Resend Free:** `ResendEmailProvider` + persisted `Idempotency-Key` (`24/24` mocked tests); live API key/domain **`OPTIONAL / BLOCKED`** (`EMAIL_PROVIDER=console` safe fallback).
