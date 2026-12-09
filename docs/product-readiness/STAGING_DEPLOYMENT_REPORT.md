# LeadPilot AI — Staging Deployment Report

**Date:** 2026-12-09  
**Status:** **NOT DEPLOYED — EXTERNAL ACCOUNT & PLAN APPROVAL REQUIRED**

## 1. Local & CI Readiness
- **GitHub Actions (`ci.yml`):** Verified `48283277706` (`Backend Tests & Migrations`, `Frontend Type-Check, Test, Lint & Build`, and `Docker Build & PostgreSQL 16 Runtime Acceptance` all green prior to Phase 10 commit; Phase 10 commit triggers fresh CI verification).
- **Render (`render.yaml`, `backend/Dockerfile`):** Configured with `exec uvicorn`, `PORT` expansion, `/health`, `sync: false` secrets, and optional `REDIS_URL` support for distributed rate limiting & token revocation.
- **Supabase PostgreSQL 16:** `asyncpg` + `psycopg2` verified on `postgres:16-alpine` (`001`–`010`, `010 (head)`).
- **Vercel & Resend:** Next.js `15.5.29` `withCredentials` + `X-CSRF-Token` client verified; `ResendEmailProvider` with persisted `Idempotency-Key` verified (`24/24` mocked tests).

## 2. Exact External Blockers
- **Vercel (`vercel whoami`):** `No existing credentials found` — unauthenticated, and commercial deployment requires **Vercel Pro** plan approval (Hobby prohibits commercial SaaS).
- **Render / Supabase / Resend:** CLI/account credentials, `REDIS_URL`, Supabase live TLS connection string, and Resend verified domain (`SPF`/`DKIM`) are not provisioned locally.
- **Cross-Origin Cookie Note for Hosted Staging:** When Vercel (`*.vercel.app`) and Render (`*.onrender.com`) are on different domains, configure `COOKIE_SAMESITE=none`, `COOKIE_SECURE=true`, and exact `CORS_ORIGINS=https://<staging-frontend>` on Render (or proxy `/api/v1` through the frontend domain).
