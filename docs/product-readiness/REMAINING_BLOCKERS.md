# LeadPilot AI — Remaining Blockers Register

**Date:** 2026-12-09

| # | Blocker | Category | Impact | Exact Unblock Action |
| --- | --- | --- | --- | --- |
| 1 | **Unprovisioned Cloud Staging Providers** | Infrastructure | Hosted Render, Supabase PG 16, Vercel, Redis (`REDIS_URL`), and Resend acceptance tests are **NOT RUN** (`vercel whoami` unauthenticated) | Provision Render, Supabase, Upstash/Render Redis, and Resend (`SPF`/`DKIM`); enter `sync: false` secrets and run `docs/staging/staging-validation-plan.md`. |
| 2 | **Vercel Pro Commercial Plan Approval** | Licensing | Vercel Hobby prohibits commercial SaaS deployments | Obtain budget approval and upgrade Vercel project to **Vercel Pro**. |
| 3 | **3 Production npm Advisories (`SEC-06`)** | Dependencies | `postcss@8.4.31`, `next@15.5.29`, `zod@3.25.76` flagged by `npm audit --omit=dev` | Plan controlled major upgrade to `next@16.x` and `zod@4.x` with full regression testing. |
| 4 | **Commercial & Legal Gaps (`SEC-07`, Billing, DPDP)** | Product / Legal | Missing online payment gateway, self-serve password reset email flow, and DPDP Act 2023 legal sign-off / Privacy Policy / ToS | Implement before commercial onboarding. |
