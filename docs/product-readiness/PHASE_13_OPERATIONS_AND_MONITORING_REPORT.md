# LeadPilot AI — Phase 13 Operations & Free-Tier Monitoring Report

**Date:** 2026-12-09  
**Status:** **`PREPARED / LIVE MONITORING PENDING PROVISIONING`**  
**Cost Budget:** `$0 / ₹0` (free provider-native observability only; zero paid APM tools)

## Free Provider-Native Observability Plan
| Service | Native Free Telemetry | Key Free-Tier Limits to Watch |
| --- | --- | --- |
| **Supabase Free** | Dashboard Database Health & Storage/Usage tabs | `500 MB` DB size; auto-pauses after 7 days of inactivity |
| **Upstash Free** | Console Data Browser & Daily Command / Bandwidth charts | `256 MB` memory & free-tier command quota; `REDIS_FAIL_CLOSED_IN_PRODUCTION=true` |
| **Render Free** | Service Logs & `/health` / `/ready` checks | `512 MB` RAM; spins down after 15m idle (30–60s cold starts) |
| **Cloudflare Workers Free** | Workers Analytics & `wrangler tail` real-time logs | `100,000` req/day, `10 ms` CPU time/request, `3 MiB` compressed script limit |
| **GitHub Actions** | [LeadPilot AI CI](https://github.com/ethicbids-tech/Lead-Pilot-AI/actions) | Backend pytest, Alembic `010`, frontend build/tests, Docker PG 16 acceptance |
