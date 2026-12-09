# LeadPilot AI — Staging Implementation Preparation Report

**Date:** 2026-12-08  
**Base Commit:** `8af04f062c712c1adabdeb2128ca9f358b044d0c` (`master`)  
**Scope:** Local implementation, compatibility updates, verification, and documentation for staging deployment on **Render**, **Supabase PostgreSQL 16**, **Vercel**, and **Resend**. No cloud resources were created, deployed, or modified, and no changes were committed or pushed.

---

## 1. Executive Summary

The LeadPilot AI repository has been prepared locally for staging deployment across the four selected providers:
- **Backend (Render):** `render.yaml` and `backend/Dockerfile` updated for Render Free/Starter staging (`region: singapore`, `healthCheckPath: /health`, `PORT` binding, `WEB_CONCURRENCY`, no `preDeployCommand`).
- **Database (Supabase PostgreSQL 16):** `backend/app/core/config.py`, `backend/app/core/database.py`, `backend/alembic/env.py`, and `backend/.env.staging.example` updated to support Supabase Session Pooler (`asyncpg` with `ssl="require"`, normalized `postgres://` URLs, `DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=10`) and Direct PostgreSQL (`psycopg2`) for Alembic migrations.
- **Transactional Email (Resend):** `backend/app/core/email.py` updated with `ResendEmailProvider` (`httpx.AsyncClient`, bounded 3-attempt retry on `429`/`>=500`/network error, fail-fast on non-429 `4xx`, no key or token logging) and non-dev `accept_url` redaction in `ConsoleEmailProvider`.
- **Frontend (Vercel):** `frontend/src/lib/auth.ts` updated so auth cookies set `secure` dynamically when served over HTTPS (`window.location.protocol === 'https:'`), preserving `sameSite: 'lax'`.

All local backend (`111/111` pytest, `alembic heads`, `verify_system`, `pip check`), Docker Compose syntax (`docker compose config -q`), and frontend (`type-check`, `vitest` `4/4`, `lint`, `next build` on `15.5.29`) checks passed. Live external provider tests (Supabase PG 16, Render deploy, Vercel deploy, Resend live email delivery) remain blocked locally due to absence of cloud credentials/accounts and Docker Desktop daemon availability.

---

## 2. Selected Staging Stack

| Component | Provider | Staging Configuration |
| --- | --- | --- |
| Backend API | **Render** | FastAPI + Uvicorn (`plan: free`, `region: singapore`, `healthCheckPath: /health`) |
| Database | **Supabase PostgreSQL 16** | Session Pooler (`asyncpg`, port `5432`, TLS) + Direct (`psycopg2`, port `5432`) |
| Frontend Web | **Vercel** | Next.js `15.5.29` (`NEXT_PUBLIC_API_URL`) |
| Transactional Email | **Resend** | `ResendEmailProvider` via `https://api.resend.com/emails` |

---

## 3. Codebase Changes Summary

| File | Change Summary |
| --- | --- |
| `backend/app/core/config.py` | Added `DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=10`, `DB_SSL_REQUIRE=False`, `DB_STATEMENT_CACHE_SIZE=None`, `EMAIL_PROVIDER`, `RESEND_API_KEY`, `RESEND_FROM_ADDRESS`, and properties `async_database_url`, `sync_database_url`, `async_ssl_required`. |
| `backend/app/core/database.py` | Configured `async_engine` and `sync_engine` using normalized URLs, conservative pool sizing, `pool_timeout=30`, `pool_recycle=1800`, and conditional `connect_args` (`ssl="require"`, `statement_cache_size`) for `asyncpg`. |
| `backend/alembic/env.py` | Imported `from app.models import Base` so all 11 ORM models register, and set `sqlalchemy.url` to `settings.sync_database_url`. |
| `backend/app/core/email.py` | Implemented `ResendEmailProvider` with bounded retry (`429`/`>=500`/network error), fail-fast on non-429 `4xx`, and no secret/token logging; added non-dev `accept_url` redaction in `ConsoleEmailProvider`. |
| `backend/Dockerfile` | Updated Stage 4 production `CMD` to bind `--host 0.0.0.0 --port ${PORT:-8000} --workers ${WEB_CONCURRENCY:-1}`. |
| `render.yaml` | Configured `leadpilot-ai-staging-backend` with `EMAIL_PROVIDER=resend`, `DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=10`, `DB_SSL_REQUIRE=true`, `sync: false` secrets, and removed `preDeployCommand`. |
| `backend/.env.staging.example` | Updated with Supabase Session Pooler, Direct PostgreSQL, and Resend placeholder variables. |
| `frontend/src/lib/auth.ts` | Updated `storeTokens` cookie `secure` flag to `typeof window !== 'undefined' && window.location.protocol === 'https:'`. |
| `backend/tests/test_invitations.py` | Added `test_20_resend_provider_success_and_retry`, `test_21_resend_provider_4xx_fails_fast_and_reports_honestly`, and `test_22_supabase_database_url_normalization`. |

---

## 4. Provider Compatibility Assessment

- **Supabase PostgreSQL 16:** URL normalization handles `postgres://`, `postgresql://`, and `?sslmode=require` safely for both `asyncpg` and `psycopg2`. Pool size (`5` + `10` overflow) fits Supabase Free Session Pooler limits when `WEB_CONCURRENCY=1`. Live PostgreSQL 16 execution was not tested locally.
- **Render:** `render.yaml` aligns with `backend` root, `healthCheckPath: /health`, and `PORT` binding in `backend/Dockerfile`. Free tier spins down after 15 minutes of inactivity (~30–60s cold start).
- **Vercel:** Next.js `15.5.29` builds cleanly (`17` routes) with `NEXT_PUBLIC_API_URL` and HTTPS-aware auth cookies. **Commercial restriction:** Vercel Hobby prohibits commercial use; **Vercel Pro** approval is required before any commercial or pilot deployment.
- **Resend:** Async `httpx` client handles transient `429`/`5xx` retries and fails fast on `401`/`422` without blocking invitation persistence. Live delivery requires a verified custom domain (`SPF`/`DKIM`) in Resend.

---

## 5. Local Verification Results

### Backend Verification (run after final backend/test edit)
| Check | Command | Result | Exit Code |
| --- | --- | --- | --- |
| Pytest suite | `python -m pytest tests/ -v --tb=short` | **111 passed** in 38.02s (0 failed, 0 skipped, 0 warnings) | `0` |
| Alembic heads | `python -m alembic heads` | `009 (head)` | `0` |
| System self-check | `python -m app.scripts.verify_system` | Security/JWT, Lead Scoring (`90/100`), Bilingual AI (EN/TA) passed | `0` |
| Python dependencies | `python -m pip check` | `No broken requirements found.` | `0` |
| Docker Compose config | `docker compose config -q` | Valid syntax | `0` |

### Frontend Verification (run after final frontend edit)
| Check | Command | Result | Exit Code |
| --- | --- | --- | --- |
| TypeScript check | `npm run type-check` | 0 errors | `0` |
| Vitest suite | `npm test` | **4 passed** in 1.64s (`src/__tests__/utils.test.ts`) | `0` |
| ESLint | `npm run lint` | 0 errors, 6 pre-existing `react-hooks/exhaustive-deps` warnings | `0` |
| Production build | `npm run build` | Compiled 17 routes (`Next.js 15.5.29`) | `0` |
| Production npm audit | `npm audit --omit=dev` | 3 advisories (`0` critical, `2` high, `1` moderate: `postcss <=8.5.22`, `next` via `postcss`, `zod <4.6.6`) | `1` |

---

## 6. Security & Residual Risks

1. **Frontend production npm advisories (3 remaining):** `postcss <=8.5.22` (moderate), `next` transitive `postcss` dependency (high), and `zod <4.6.6` (high). No breaking upgrades were forced (`npm audit fix --force` avoided); monitor upstream `next`/`zod` patch releases.
2. **Untested live infrastructure:** TLS handshake against live Supabase PG 16, Alembic `001`–`009` execution on PostgreSQL 16, Render container boot, Vercel HTTPS deployment, and Resend live email delivery have not been executed because no cloud credentials or Docker daemon are present locally.
3. **Vercel licensing:** Hobby tier cannot be used for commercial/pilot operations; upgrade to Vercel Pro before commercial rollout.

---

## 7. Staging Documentation Index

All staging guides are located in `docs/staging/`:
- `docs/staging/staging-architecture.md`
- `docs/staging/provider-compatibility-report.md`
- `docs/staging/supabase-postgresql-setup.md`
- `docs/staging/render-backend-setup.md`
- `docs/staging/vercel-frontend-setup.md`
- `docs/staging/resend-email-setup.md`
- `docs/staging/staging-environment-variables.md`
- `docs/staging/staging-migration-runbook.md`
- `docs/staging/staging-security-checklist.md`
- `docs/staging/staging-validation-plan.md`
- `docs/staging/staging-cost-and-limitations.md`

---

## 8. External Blockers (Not Executable Locally)

- No Supabase PostgreSQL 16 instance or connection string available locally.
- Docker Desktop daemon is not running locally (live container build/run skipped).
- No Render, Vercel, or Resend accounts, API keys, or verified sending domains provisioned.

---

## 9. Next Actions for Staging Deployment (Manual / Post-Approval)

1. Review and commit the local staging preparation changes when ready.
2. Provision Supabase PostgreSQL 16, run `python -m alembic upgrade head` via `DATABASE_URL_SYNC` per `docs/staging/staging-migration-runbook.md`.
3. Provision Resend domain verification (`SPF`/`DKIM`) and generate API key.
4. Deploy backend on Render via `render.yaml` and configure `sync: false` secrets.
5. Deploy frontend on Vercel with `NEXT_PUBLIC_API_URL` (and obtain Vercel Pro approval before any commercial/pilot use).
6. Execute `docs/staging/staging-validation-plan.md` end-to-end.

---

## 10. Readiness Verdict

**LOCAL STAGING PREPARATION COMPLETE — READY FOR COMMIT & EXTERNAL PROVISIONING.**  
No production deployment, cloud provisioning, or Git commit/push was performed.
