# LeadPilot AI — Remaining Blockers Register

**Date:** 2026-12-09  
**Current Classification:** **`PHASE 13 — BLOCKED`**

| # | Blocker | Category | Impact | Exact Unblock Action |
| --- | --- | --- | --- | --- |
| 1 | **Free-Tier Cloud Accounts Not Authenticated / Provisioned** | Provisioning | `wrangler whoami` unauthenticated; Supabase Free, Upstash Free, Render Free, and Resend Free credentials (`SUPABASE_ACCESS_TOKEN`, `UPSTASH_API_KEY`, `RENDER_API_KEY`, `CLOUDFLARE_API_TOKEN`, `RESEND_API_KEY`) are not configured | Run `npx wrangler login` in `frontend/`, create $0 Free projects on Supabase & Upstash (no card), connect Render Blueprint (`render.yaml`), and set `sync: false` secrets. |
| 2 | **Hosted Runtime & Live Upstash / Cloudflare `10 ms` CPU Validation** | Hosted E2E | Hosted HTTPS `Set-Cookie`, live `rediss://` TLS handshake, live Supabase `alembic upgrade head`, and live Worker `10 ms` CPU constraints are `NOT RUN / BLOCKED` | Deploy Render Free + Cloudflare Workers Free and run the Phase 13 hosted authentication, multi-tenancy, and E2E acceptance suite. |
| 3 | **Resend Free Domain & Recipient Limits** | Email | `onboarding@resend.dev` sends only to account owner; custom domain requires `SPF`/`DKIM`/`DMARC` DNS | Verify staging subdomain DNS records in Resend or use `EMAIL_PROVIDER=console` for initial staging. |
| 4 | **3 Production npm Advisories (`SEC-06`) & Commercial Gaps** | Dependencies / Legal | `postcss` (`8.4.31` nested), `next@15.5.29`, `zod@3.25.76` (all deferred major upgrades, `0` critical); missing payment gateway, self-serve password reset (`SEC-07`), and DPDP Act 2023 legal sign-off | Plan controlled major upgrades (`next@16.x`, `zod@4.x`) and complete commercial/legal gates before production launch. |
