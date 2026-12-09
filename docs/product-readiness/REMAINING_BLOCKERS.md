# LeadPilot AI — Remaining Blockers Register

**Date:** 2026-12-09

| # | Blocker | Category | Impact | Exact Unblock Action |
| --- | --- | --- | --- | --- |
| 1 | **Free-Tier Cloud Accounts Not Created** | Provisioning | Supabase Free, Upstash Free, Render Free, Cloudflare Workers Free, and Resend Free accounts/tokens are not provisioned locally | Create $0 accounts (no card), set `sync: false` secrets, and run `alembic upgrade head` + hosted acceptance checklist. |
| 2 | **Live Upstash Redis `rediss://` & Cloudflare `10 ms` CPU Runtime** | Runtime Verification | Local Docker daemon is stopped and cloud credentials are absent (`@opennextjs/cloudflare` dry-run passed at `1.18 MiB` gzip vs `3 MiB` limit, but live edge `10 ms` CPU & Upstash `rediss://` remain `BLOCKED`) | Provision Upstash Free + Cloudflare Workers Free and run hosted login, refresh, CSRF, and rate-limit smoke tests. |
| 3 | **Resend Free Domain & Recipient Limits** | Email | `onboarding@resend.dev` sends only to account owner; custom domain requires `SPF`/`DKIM`/`DMARC` DNS | Verify staging subdomain DNS records in Resend. |
| 4 | **3 Production npm Advisories (`SEC-06`) & Commercial Gaps** | Dependencies / Legal | `postcss`, `next@15.5.29`, `zod@3.25.76`; missing payment gateway, self-serve password reset (`SEC-07`), and DPDP Act 2023 legal sign-off | Plan controlled major upgrades (`next@16.x`, `zod@4.x`) and complete commercial/legal gates before launch. |
