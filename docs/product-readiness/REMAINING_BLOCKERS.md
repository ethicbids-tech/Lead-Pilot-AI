# LeadPilot AI — Remaining Blockers Register

**Date:** 2026-12-09  
**Current Classification:** **`STAGING BLOCKED — EXTERNAL ACCESS REQUIRED`**

| # | Blocker | Category | Impact | Exact Unblock Action |
| --- | --- | --- | --- | --- |
| 1 | **Free-Tier Cloud Accounts Not Authenticated / Provisioned** | Provisioning | `wrangler whoami` unauthenticated; Supabase Free, Upstash Free, Render Free, and Resend Free credentials (`SUPABASE_ACCESS_TOKEN`, `UPSTASH_API_KEY`, `RENDER_API_KEY`, `CLOUDFLARE_API_TOKEN`, `RESEND_API_KEY`) are not configured | Run `npx wrangler login` in `frontend/`, create $0 Free projects on Supabase & Upstash (no card), connect Render Blueprint (`render.yaml`), and set `sync: false` secrets. |
| 2 | **Hosted Runtime, Auth & E2E Acceptance (`Phases 17–24`)** | Hosted E2E | Hosted HTTPS `Set-Cookie`, live `rediss://` TLS handshake, live Supabase `alembic upgrade head`, and live Worker `10 ms` CPU constraints are `NOT VERIFIED / BLOCKED` | Deploy Render Free + Cloudflare Workers Free and run the hosted authentication, multi-tenancy, and E2E acceptance suite. |
| 3 | **Backend `python-jose` / `ecdsa` & Frontend Major Advisories** | Dependencies | Backend: `python-jose==3.5.0` (`PYSEC-2026-4298`) & `ecdsa==0.19.2` (`PYSEC-2026-1325`, no upstream fix; `HS256` used, not ECDSA). Frontend: `postcss`, `next@15.5.29`, `zod@3.25.76` (`0` critical; deferred major upgrades) | Plan `PyJWT` migration and controlled major upgrades (`next@16.x`, `zod@4.x`) before production launch. |
| 4 | **Commercial & Legal Production Gates** | Legal / Product | Missing payment gateway, self-serve password reset (`SEC-07`), automated backups, and DPDP Act 2023 legal sign-off | Complete commercial/legal gates and move off Free tiers before production. |
