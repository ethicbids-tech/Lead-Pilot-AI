# LeadPilot AI — Free-Tier Infrastructure Plan ($0 Staging)

**Date:** 2026-12-09  
**Classification:** **Temporary Testing / Staging Infrastructure Only (NOT Production-Ready)**

## Target $0 Stack
| Layer | Provider (Free Tier) | Connection / Integration | Free-Tier Constraints & Verification |
| --- | --- | --- | --- |
| **Database** | **Supabase Free PostgreSQL 16** | `asyncpg` Session Pooler (`DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=10`, `ssl="require"`) + `psycopg2` Direct migrations (`010 (head)`) | `500 MB` DB storage, pauses after 7 days inactivity |
| **Redis** | **Upstash Free** | `redis==6.4.0` (`rediss://...` TLS + AUTH for `.set(..., nx=True, ex=...)` & `.pipeline()`) | `256 MB` / daily-monthly command quota; `REDIS_FAIL_CLOSED_IN_PRODUCTION=true` (live `rediss://` runtime pending provisioning) |
| **Backend** | **Render Free** | `render.yaml` (`plan: free`, Docker `backend/Dockerfile`, `exec uvicorn`, `/health`, `autoDeploy: false`) | `512 MB` RAM, sleeps after 15m inactivity (30–60s cold start), no `preDeployCommand` |
| **Frontend** | **Cloudflare Workers Free** | `frontend/wrangler.jsonc` + `frontend/open-next.config.ts` + hardened `/api/v1/*` proxy (`route.ts`) | `10 ms` CPU time / request & `3 MB` compressed Worker bundle limit (**verified `1.18 MiB` gzipped** via `wrangler deploy --dry-run`; Chromium/Firefox/WebKit cookies verified) |
| **Email** | **Resend Free** | `ResendEmailProvider` + persisted `Idempotency-Key` | `100` emails/day, `3,000`/month; `onboarding@resend.dev` sends ONLY to account owner without custom domain DNS (`SPF`/`DKIM`/`DMARC`) |

> **Explicit Commercial Policy:** Vercel Hobby is **not** used because LeadPilot AI is a commercial SaaS product. Render Free is strictly temporary testing infrastructure.
