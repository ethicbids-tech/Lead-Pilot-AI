# LeadPilot AI — Staging Environment Variables

> **Scope:** Reference matrix for configuring staging environment variables across **Render** (backend), **Vercel** (frontend), **Supabase** (PostgreSQL 16), and **Resend** (transactional email). Do not commit real secrets to Git.

## 1. Backend Variables (Render Web Service)

| Variable | Required | Staging Value / Format | Secret (`sync: false`) | Notes |
| --- | --- | --- | --- | --- |
| `ENVIRONMENT` | Yes | `staging` | No | Enables non-dev redaction in logs and strict runtime checks |
| `SECRET_KEY` | Yes | 64-char random hex/URL-safe string | Yes | Generated via Render `generateValue: true` or CSPRNG |
| `JWT_ALGORITHM` | No | `HS256` | No | Default in `backend/app/core/config.py` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `30` | No | Short-lived access token |
| `REFRESH_TOKEN_EXPIRE_DAYS` | No | `7` | No | Refresh token lifetime |
| `DATABASE_URL` | Yes | `postgresql+asyncpg://postgres.<ref>:<pw>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require` | Yes | Supabase **Session Pooler** (port `5432`, IPv4-compatible) |
| `DATABASE_URL_SYNC` | Yes | `postgresql+psycopg2://postgres:<pw>@db.<ref>.supabase.co:5432/postgres?sslmode=require` | Yes | Supabase **Direct Connection** for Alembic migrations and `pg_dump` |
| `DB_POOL_SIZE` | No | `5` | No | Conservative pool size for Supabase Session Pooler limits |
| `DB_MAX_OVERFLOW` | No | `10` | No | Burst connections above `DB_POOL_SIZE` |
| `DB_SSL_REQUIRE` | No | `true` | No | Forces `ssl="require"` for `asyncpg` connections |
| `DB_STATEMENT_CACHE_SIZE` | No | Unset (or `0` for Transaction Pooler) | No | Leave unset for Session Pooler; set `0` if switching to port `6543` |
| `CORS_ORIGINS` | Yes | `https://<your-vercel-app>.vercel.app` | Yes | Comma-separated HTTPS origin(s) of Vercel staging deployment |
| `FRONTEND_URL` | Yes | `https://<your-vercel-app>.vercel.app` | Yes | Used to build invitation `accept_url` links |
| `EMAIL_PROVIDER` | Yes | `resend` | No | Dispatches transactional emails via Resend HTTP API |
| `RESEND_API_KEY` | Yes | `re_...` | Yes | Resend API key with sending permission |
| `RESEND_FROM_ADDRESS` | Yes | `LeadPilot AI <noreply@<verified-domain>>` | Yes | Must match a verified domain in Resend |
| `AI_PROVIDER` | No | `mock` (or `anthropic`) | No | `mock` avoids external LLM billing in staging |
| `WEB_CONCURRENCY` | No | `1` | No | Matches Render Free/Starter memory budget |

## 2. Frontend Variables (Vercel Project)

| Variable | Required | Staging Value / Format | Scope | Notes |
| --- | --- | --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | Yes | `https://<your-render-service>.onrender.com` | Preview / Production | Public backend API base URL (no trailing slash) |

## 3. Security Rules for Environment Variables

1. Never store `DATABASE_URL`, `DATABASE_URL_SYNC`, `SECRET_KEY`, or `RESEND_API_KEY` in `render.yaml`, `.env.staging.example`, or frontend `NEXT_PUBLIC_*` variables.
2. `backend/.env.staging.example` and `frontend/.env.staging.example` contain placeholders only.
3. In `render.yaml`, sensitive values are marked `sync: false` so Render prompts for them in the dashboard without committing secrets to Git.
