# Phase 12 — Staging Infrastructure Configuration
**Date:** 2026-12-08  
**Status:** **CONFIGURED LOCALLY** (Cloud provisioning blocked awaiting accounts/approval)

## Deliverables Created
- [backend/.env.staging.example](file:///e:/ethic%20ai/backend/.env.staging.example) — Staging backend template (placeholders only)
- [frontend/.env.staging.example](file:///e:/ethic%20ai/frontend/.env.staging.example) — Staging frontend template (`NEXT_PUBLIC_API_URL` only)
- [render.yaml](file:///e:/ethic%20ai/render.yaml) — Render Docker Blueprint targeting `backend/Dockerfile` (`production` stage, `/health` probe, `singapore` region)
- [docker-compose.yml](file:///e:/ethic%20ai/docker-compose.yml) — Verified with `docker compose config -q` (`0` warnings; Docker Desktop daemon not running locally)

## Architecture
- **Frontend:** Vercel (Next.js 15, automatic HTTPS)
- **Backend:** Render (`leadpilot-ai-backend`, `pool_size=10`, `max_overflow=20`, `pool_recycle=1800`, `/health` & `/ready`, `X-Request-ID`, OWASP security headers)
- **Database:** Managed PostgreSQL 16 (Supabase / Neon, `ap-south-1` / `ap-southeast-1`, `?ssl=require`)
- **Email:** Configurable SMTP (`EMAIL_PROVIDER=smtp`, port `587` `STARTTLS`)
