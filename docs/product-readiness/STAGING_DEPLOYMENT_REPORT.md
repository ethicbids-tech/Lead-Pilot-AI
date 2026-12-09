# LeadPilot AI — Staging Deployment Report

**Date:** 2026-12-09  
**Classification:** **`CLOUD PROVISIONING INCOMPLETE`**

## 1. Account & CLI Audit (Observed)
- **GitHub CLI (`gh`):** Installed & authenticated (`ethicbidstechnologies-art`), GitHub Actions Run [`48296361072`](https://github.com/ethicbids-tech/Lead-Pilot-AI/actions/runs/48296361072) green (`3/3` jobs).
- **Vercel CLI (`vercel`):** Installed (`v58.9.0`), **unauthenticated** (`VERCEL_TOKEN_SET=False`, no `auth.json`). Requires **Vercel Pro** commercial plan approval (Hobby prohibits commercial SaaS).
- **Render:** `CLI_RENDER=False`, `RENDER_API_KEY_SET=False`.
- **Supabase:** `CLI_SUPABASE=False`, `SUPABASE_ACCESS_TOKEN_SET=False`.
- **Resend / Managed Redis:** `RESEND_API_KEY_SET=False`, `REDIS_URL` not provisioned.

## 2. Staging Manifests Updated (Phase 12)
- [render.yaml](file:///e:/ethic%20ai/render.yaml): Added `REDIS_URL` (`sync: false`), `REDIS_FAIL_CLOSED_IN_PRODUCTION="true"`, `COOKIE_SAMESITE="none"`, `COOKIE_SECURE="true"`, and `COOKIE_DOMAIN=""` so cross-origin Vercel <-> Render `HttpOnly` cookies & TLS Redis (`rediss://...`) work cleanly.
- [backend/.env.staging.example](file:///e:/ethic%20ai/backend/.env.staging.example): Updated with `COOKIE_SAMESITE=none`, `COOKIE_SECURE=true`, `REDIS_URL=rediss://...`, and `REDIS_FAIL_CLOSED_IN_PRODUCTION=true`.

## 3. Exact Manual Cloud Provisioning Procedure
1. **Supabase PostgreSQL 16:** Create staging project -> copy Session Pooler (`postgresql+asyncpg://...`) to `DATABASE_URL` and Direct (`postgresql+psycopg2://...`) to `DATABASE_URL_SYNC` -> run `python -m alembic upgrade head` (`010 (head)`).
2. **Managed Redis:** Provision TLS Redis (`rediss://...`) -> set `REDIS_URL`.
3. **Resend:** Add staging subdomain -> publish `SPF` + `DKIM` + `DMARC` DNS records -> verify domain -> copy API key to `RESEND_API_KEY`.
4. **Render Backend:** Connect `ethicbids-tech/Lead-Pilot-AI` via `render.yaml` (`autoDeploy: false`, Docker runtime) -> enter `sync: false` secrets -> verify `/health` and `/ready`.
5. **Vercel Pro Frontend:** Upgrade/approve **Vercel Pro** -> deploy `frontend/` with `NEXT_PUBLIC_API_URL=https://<render-staging-url>` -> set `CORS_ORIGINS` and `FRONTEND_URL` on Render to the exact `https://` Vercel URL.
