# LeadPilot AI — Provider Compatibility Report
**Date:** 2026-12-08

| Provider | Compatibility Fix Implemented | Status |
|---|---|---|
| **Supabase PostgreSQL 16** | Added `async_database_url` & `sync_database_url` normalization (`postgres://` → `postgresql+asyncpg://` / `postgresql+psycopg2://`), stripped `sslmode=` for `asyncpg` in favor of `connect_args={"ssl": "require"}`, sized pool (`DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=10`, `pool_recycle=1800`), updated `alembic/env.py` to import all 11 models via `app.models` | Ready for live DB verification |
| **Render** | Updated `backend/Dockerfile` CMD to bind `0.0.0.0:${PORT:-8000}` with `${WEB_CONCURRENCY:-1}`; updated `render.yaml` (`plan: free`, `autoDeploy: false`, `healthCheckPath: /health`, no `preDeployCommand`) | Ready for staging service creation |
| **Resend** | Implemented `ResendEmailProvider` in `backend/app/core/email.py` using `httpx.AsyncClient`, 3-attempt bounded retry on `429`/`5xx`/network errors, fail-fast on `4xx`, zero secret/token logging | Verified via mocked tests (`test_20`, `test_21`) |
| **Vercel** | Verified Next.js `15.5.29` build, updated `frontend/src/lib/auth.ts` cookies to set `secure: true` automatically on `https://`, documented `NEXT_PUBLIC_API_URL` & Vercel Pro commercial restriction | Ready for staging project |
