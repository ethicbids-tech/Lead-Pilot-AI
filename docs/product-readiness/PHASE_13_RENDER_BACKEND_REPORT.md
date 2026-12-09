# LeadPilot AI — Phase 13 Render Free (FastAPI Backend) Deployment Report

**Date:** 2026-12-09  
**Status:** **`BLOCKED` (Render Account & Blueprint Not Connected)**  
**Classification:** **Temporary Internal Staging Only — NOT Production-Ready**

## 1. Blueprint & Docker Verification
- **[render.yaml](file:///e:/ethic%20ai/render.yaml):**
  - `type: web`, `name: leadpilot-ai-staging-backend`, `runtime: docker`
  - `dockerfilePath: ./backend/Dockerfile`, `dockerContext: ./backend`
  - `plan: free`, `region: singapore`, `autoDeploy: false`, `healthCheckPath: /health`
  - `ENVIRONMENT: staging`, `REDIS_FAIL_CLOSED_IN_PRODUCTION: "true"`, `DB_POOL_SIZE: "5"`, `DB_MAX_OVERFLOW: "10"`, `DB_SSL_REQUIRE: "true"`
  - Secrets (`DATABASE_URL`, `DATABASE_URL_SYNC`, `REDIS_URL`, `CORS_ORIGINS`, `FRONTEND_URL`, `RESEND_API_KEY`, `RESEND_FROM_ADDRESS`, `AI_API_KEY`) marked `sync: false` (`SECRET_KEY` via `generateValue: true`).
  - Note: When fronted by Cloudflare Workers same-origin `/api/v1/*` proxy, `COOKIE_SAMESITE` may be tightened from `"none"` to `"lax"`.
- **Docker CI (`48305183843`):** Production Docker build, non-root `appuser` + layer secret scan, `/health`, `/ready`, PG 16 acceptance, container restart & graceful shutdown all passed in GitHub Actions.

## 2. Live Render Free Status & Limitations
- **Account / CLI:** `render` CLI not installed; `RENDER_API_KEY` is `NOT SET`. Live Render service URL does not exist yet (**`BLOCKED`**).
- **Documented Free Limitations:** `512 MB` RAM, spins down after 15 minutes of inactivity (30–60s cold starts), ephemeral filesystem, no persistent disks, no `preDeployCommand`, no production SLA.
