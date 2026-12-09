# LeadPilot AI — Remaining Blockers Register

**Date:** 2026-12-09

| # | Blocker | Category | Impact | Exact Unblock Action |
| --- | --- | --- | --- | --- |
| 1 | **Free-Tier Cloud Accounts Not Created** | Provisioning | Supabase Free, Upstash Free, Render Free, Cloudflare Workers Free, and Resend Free accounts/tokens are not provisioned locally | Create $0 accounts (no card), set `sync: false` secrets, and run `alembic upgrade head` + hosted acceptance checklist. |
| 2 | **Cloudflare 3 MB Worker Bundle Check** | Frontend Hosting | `@opennextjs/cloudflare` dry-run build not verified against Cloudflare Free's 3 MB compressed Worker limit | Run `@opennextjs/cloudflare` build + `wrangler deploy --dry-run` once Cloudflare account is set up. |
| 3 | **Resend Free Domain & Recipient Limits** | Email | `onboarding@resend.dev` sends only to account owner; custom domain requires `SPF`/`DKIM`/`DMARC` DNS | Verify staging subdomain DNS records in Resend. |
| 4 | **Firefox & WebKit Browser Cookie Tests** | Testing | Only Chromium was installed locally (`PW_COOKIE_EXIT=0`); Firefox & WebKit browsers were `NOT RUN` | Install Playwright `firefox`/`webkit` or test on staging URLs in Firefox/Safari. |
| 5 | **3 Production npm Advisories (`SEC-06`) & Commercial Gaps** | Dependencies / Legal | `postcss`, `next@15.5.29`, `zod@3.25.76`; missing payment gateway, self-serve password reset (`SEC-07`), and DPDP Act 2023 legal sign-off | Plan controlled major upgrades (`next@16.x`, `zod@4.x`) and complete commercial/legal gates before launch. |
