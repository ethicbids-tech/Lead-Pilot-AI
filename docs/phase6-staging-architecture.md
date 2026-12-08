# LeadPilot AI — Cost-Conscious Staging Architecture
**Date:** 2026-12-08  
**Target:** Controlled Institutional Pilot & Staging Validation

---

## 1. Recommended Low-Cost Staging Stack

| Layer | Recommended Option | Cost Tier | Alternative |
|---|---|---|---|
| **Frontend (Next.js 15)** | **Vercel** (Hobby/Pro) | Free tier for staging | Cloudflare Pages / Docker |
| **Backend (FastAPI + Python 3.14)** | **Render** or **Railway** (Docker target `production`) | ~$5–$7/mo (or Render free/starter) | Fly.io |
| **Database (PostgreSQL 16)** | **Supabase** or **Neon** (Mumbai/Singapore region) | Free tier (500 MB) for staging | Railway Postgres / AWS RDS |
| **SMTP Email** | **Brevo** (free 300/day) or **Zoho Mail / SES** | Free / <$1/mo | Postmark |
| **AI Provider** | `AI_PROVIDER=mock` for dry-run; `anthropic` for pilot | $0 (mock) / pay-per-token | — |

## 2. Security & Operational Controls for Staging

- **HTTPS:** Managed TLS automatically provided by Vercel (frontend) and Render/Railway (backend).
- **Environment Secrets:** Configured strictly in platform secret stores (`DATABASE_URL`, `SECRET_KEY`, `SMTP_PASSWORD`, `AI_API_KEY`); never exposed via `NEXT_PUBLIC_*`.
- **CORS:** `CORS_ORIGINS=https://<staging-frontend-domain>` (no wildcard).
- **Logging & Monitoring:** Platform stdout logs with `X-Request-ID` correlation + UptimeRobot/BetterStack free HTTP monitor polling `/health` and `/ready` every 5 minutes.
- **Database Backups:** Automated daily `pg_dump` or managed platform daily snapshots before every migration.
