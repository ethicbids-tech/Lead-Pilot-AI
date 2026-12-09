# LeadPilot AI — Staging Security Checklist

> **Scope:** Security controls verified in the codebase and required operational checks before exposing staging to test users.

## 1. Implemented in Codebase

- [x] **TLS for Supabase PostgreSQL:** `backend/app/core/config.py` (`async_ssl_required`, `async_database_url`) and `backend/app/core/database.py` pass `ssl="require"` in `connect_args` for `asyncpg` when `DB_SSL_REQUIRE=true` or `sslmode=require` is present in `DATABASE_URL`.
- [x] **No secrets in templates:** `render.yaml` marks `SECRET_KEY`, `DATABASE_URL`, `DATABASE_URL_SYNC`, `CORS_ORIGINS`, `FRONTEND_URL`, `RESEND_API_KEY`, and `RESEND_FROM_ADDRESS` with `sync: false`. `backend/.env.staging.example` and `frontend/.env.staging.example` contain placeholders only.
- [x] **Secret & invitation token redaction:** `ResendEmailProvider` in `backend/app/core/email.py` never logs `RESEND_API_KEY` or invitation `accept_url` tokens. `ConsoleEmailProvider` redacts `accept_url` when `ENVIRONMENT` is not `development` or `testing`.
- [x] **HTTPS-aware auth cookies:** `frontend/src/lib/auth.ts` sets `secure: typeof window !== 'undefined' && window.location.protocol === 'https:'` on access/refresh token cookies while preserving `sameSite: 'lax'`.
- [x] **Strict CORS:** `CORS_ORIGINS` is explicitly configured per environment; no wildcard `*` in staging config.
- [x] **Multi-tenant isolation & RBAC:** Preserved intact across all API routes and `app/models`.

## 2. Operational Checks Required During Provisioning

- [ ] Generate a unique 64-character `SECRET_KEY` for staging (never reuse development or production keys).
- [ ] Verify Resend sending domain (`SPF` and `DKIM` DNS records) before setting `RESEND_FROM_ADDRESS`.
- [ ] Restrict `CORS_ORIGINS` on Render to the exact `https://<app>.vercel.app` staging origin.
- [ ] Restrict Supabase database network access or rotate database password immediately if ever exposed in logs.
- [ ] Do not load real student PII into staging; use synthetic test fixtures only.
- [ ] Confirm Vercel Pro plan approval before any commercial or pilot usage (Vercel Hobby prohibits commercial deployments).
