# LeadPilot AI — Phase 27.11 Hosted Performance & Operations Report

**Date:** 2026-12-10  
**Status:** **`NOT VERIFIED / BLOCKED` (Hosted Render + Cloudflare URLs Pending)**

- **Redis Observability & Shutdown:** Application now closes both async Redis clients (`token_store` + `rate_limit`) during FastAPI `lifespan` shutdown and verifies `PING` in `/ready` when `REDIS_URL` is configured, without exposing connection strings or credentials.
- **Free-Tier Quotas:** Upstash Free (`500K` commands/month, `250 MB`), Render Free (`512 MB` RAM, 15m inactivity sleep / cold starts), Supabase Free (`500 MB`, 7d inactivity pause, no automatic PITR backups), Cloudflare Workers Free (`3 MiB` gzip, `10 ms` CPU, `100k` req/day), Resend Free (`100`/day).
- **Hosted Latency & Cold-Start Metrics:** Pending live Render + Cloudflare deployment.
