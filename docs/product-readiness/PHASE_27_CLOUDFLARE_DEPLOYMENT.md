# LeadPilot AI — Phase 27.6 / 31 Cloudflare Workers Frontend Deployment Report

**Date:** 2026-12-10  
**Status:** **`DEPLOYED (FRONTEND LIVE — BACKEND_INTERNAL_URL PENDING RENDER URL)`**  
**Account:** `Ethicbids.technologies@gmail.com's Account` (`ac91c7741bf2dc58c3384040121dfdb2`)  
**Worker Name:** `leadpilot-ai-staging-frontend`  
**Live HTTPS URL:** `https://leadpilot-ai-staging-frontend.ethicbids-technologies.workers.dev`  
**Version ID:** `25b33ea0-1a54-4495-a27e-7a16b9145f62`

## Build & Upload Metrics
- `npx opennextjs-cloudflare build` (`1.20.20`): **PASS** (`OPENNEXT_EXIT=0`, 16 Next.js `15.5.29` routes)
- `npx wrangler deploy`: **PASS** (`WRANGLER_DEPLOY_EXIT=0`, `44` uploaded static assets, `Total Upload: 5796.53 KiB / gzip: 1194.19 KiB` / `1.17 MiB` — 38.9% of 3 MiB Free limit, `Worker Startup Time: 27 ms`)
- Bindings: `env.ASSETS`, `NEXT_PUBLIC_USE_SAME_ORIGIN_PROXY ("true")`

## Live HTTP Verification
- `GET /` → `HTTP 200` (`14,648` bytes)
- `GET /login` → `HTTP 200` (`14,648` bytes)
- `GET /register` → `HTTP 200` (`16,485` bytes)
- `GET /api/v1/health` → `HTTP 503` (`{"detail":"Backend proxy not configured"}`)
- `npx wrangler secret list` → `[]` (`BACKEND_INTERNAL_URL` pending Render Free backend deployment)
