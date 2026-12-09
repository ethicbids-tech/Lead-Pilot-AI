# LeadPilot AI — Phase 12B Cloudflare Workers & OpenNext Compatibility Report

**Date:** 2026-12-09  
**Target Platform:** Cloudflare Workers Free (`3 MiB` compressed script limit, `10 ms` CPU time/request)

## 1. Tooling & Configuration Verified
- **Packages installed (`devDependencies` only):**
  - `@opennextjs/cloudflare@1.20.20`
  - `wrangler@4.172.1`
- **Production dependency impact:** `npm audit --omit=dev` remained unchanged (3 pre-existing advisories: `postcss`, `next@15.5.29`, `zod@3.25.76`; zero new production vulnerabilities).
- **Files added/updated:**
  - `frontend/open-next.config.ts` (`defineCloudflareConfig()`)
  - `frontend/wrangler.jsonc` (`name: "leadpilot-ai-staging-frontend"`, `main: ".open-next/worker.js"`, `compatibility_date: "2025-12-01"`, `compatibility_flags: ["nodejs_compat"]`, `ASSETS`, `NEXT_PUBLIC_USE_SAME_ORIGIN_PROXY: "true"`)
  - `frontend/.gitignore` (ignores `.open-next/`, `.wrangler/`, `.wrangler-dryrun/`)

## 2. Build & Bundle Size Verification
| Check | Command | Exit Code | Observed Result |
| --- | --- | --- | --- |
| OpenNext Cloudflare build | `npx opennextjs-cloudflare build` | `0` | Built all `16` Next.js `15.5.29` routes (`/` + `/api/v1/[...path]` dynamic, 14 static/app routes) and generated `.open-next/worker.js`. |
| Wrangler dry-run bundle | `npx wrangler deploy --dry-run --outdir=.wrangler-dryrun` | `0` | Read `74` static asset files; `Total Upload: 5872.52 KiB / gzip: 1210.40 KiB` (`1.18 MiB` compressed). |

- **3 MiB Free-Tier Limit Margin:** `1.18 MiB` gzipped is **39.4%** of Cloudflare Workers Free's `3 MiB` (`3,072 KiB`) compressed Worker limit.

## 3. Notes & Remaining Cloud Blockers
- **Windows optional binary:** On Windows x64, `workerd` required `@cloudflare/workerd-windows-64` (installed locally with `--no-save` during build verification; CI/Linux deploys use Linux `workerd`).
- **Live Cloudflare Workers deployment (`BLOCKED`):** No Cloudflare account/API token is provisioned (`$0` / no-card constraint), so live edge execution under Cloudflare's `10 ms` CPU-time limit remains `BLOCKED` until staging provisioning.
