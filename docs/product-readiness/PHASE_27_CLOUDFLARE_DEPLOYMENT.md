# LeadPilot AI — Phase 27.6 / 31 Cloudflare Workers Frontend Deployment Report

**Date:** 2026-12-16  
**Status:** **`DEPLOYED (FRONTEND LIVE — BACKEND_INTERNAL_URL PENDING RENDER URL)`**  
**Account:** `Ethicbids.technologies@gmail.com's Account` (`ac91c7741bf2dc58c3384040121dfdb2`)  
**Worker Name:** `leadpilot-ai-staging-frontend`  
**Live HTTPS URL:** `https://leadpilot-ai-staging-frontend.ethicbids-technologies.workers.dev`  
**Version ID:** `451e4a3d-fe2f-4b3b-bc2e-8ece5a806d58`  

## Build & Upload Metrics
- `npm run build` + `npx opennextjs-cloudflare build` (`1.20.20`): **PASS** (`OPENNEXT_EXIT=0`, 16 Next.js `15.5.29` routes)
- `npx wrangler deploy`: **PASS** (`Total Upload: 5796.95 KiB / gzip: 1194.11 KiB` / `1.17 MiB` — 38.9% of 3 MiB Free limit, `Worker Startup Time: 31 ms`)
- Proxy Hardening: Updated `PROXY_TIMEOUT_MS` to `50_000` ms in [route.ts](file:///e:/ethic%20ai/frontend/src/app/api/v1/%5B...path%5D/route.ts) to accommodate Render Free cold-start wake-up latency.
- Bindings: `env.ASSETS`, `NEXT_PUBLIC_USE_SAME_ORIGIN_PROXY ("true")`

## Live HTTP Verification
- `GET /` → `HTTP 307` (`Location: /login`)
- `GET /login` → `HTTP 200`
- `GET /register` → `HTTP 200`
- `GET /_next/static/css/0bfdfe720dd4cbc8.css` & `GET /_next/static/chunks/webpack-2981b901f22f9b6a.js` → `HTTP 200`
- `GET /api/v1/health` → `HTTP 503` (`{"detail":"Backend proxy not configured"}`)
- `npx wrangler secret list` → `[]` (`BACKEND_INTERNAL_URL` pending Render Free backend deployment)
