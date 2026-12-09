# LeadPilot AI — Remaining Blockers Register

**Date:** 2026-12-09  
**Current Classification:** **`STAGING BLOCKED — EXTERNAL ACCESS REQUIRED`**

| # | Blocker | Category | Impact | Exact Unblock Action |
| --- | --- | --- | --- | --- |
| 1 | **Free-Tier Cloud Accounts Not Authenticated / Provisioned** | Provisioning | `wrangler whoami` unauthenticated; Supabase Free, Upstash Free, Render Free, and Resend Free credentials (`SUPABASE_ACCESS_TOKEN`, `UPSTASH_API_KEY`, `RENDER_API_KEY`, `CLOUDFLARE_API_TOKEN`, `RESEND_API_KEY`) are not configured | Run `npx wrangler login` in `frontend/`, create $0 Free projects on Supabase & Upstash (no card), connect Render Blueprint (`render.yaml`), and set `sync: false` secrets. |
| 2 | **Hosted Runtime, Auth & E2E Acceptance (`Phases 17–24`)** | Hosted E2E | Hosted HTTPS `Set-Cookie`, live `rediss://` TLS handshake, live Supabase `alembic upgrade head`, and live Worker `10 ms` CPU constraints are `NOT VERIFIED / BLOCKED` | Deploy Render Free + Cloudflare Workers Free and run the hosted authentication, multi-tenancy, and E2E acceptance suite. |
| 3 | **Frontend Major-Upgrade Advisories (`SEC-06`)** | Dependencies | `postcss@8.4.31` (nested in `next@15.5.29`), `next@15.5.29`, `zod@3.25.76` (`0` critical; backend `pip-audit` is now `0` vulnerabilities after migrating `python-jose` → `PyJWT`) | Plan controlled major upgrades (`next@16.x`, `zod@4.x`) before production launch. |
| 4 | **Commercial & Legal Production Gates** | Legal / Product | Missing payment gateway, self-serve password reset (`SEC-07`), automated backups, and DPDP Act 2023 legal sign-off | Complete commercial/legal gates and move off Free tiers before production. |
