# LeadPilot AI — Free-Tier Cost, Quotas & Billing Guardrails

**Date:** 2026-12-09

## Strict $0 / No Auto-Upgrade Guardrails
- **No payment card required / no pay-as-you-go:** All selected staging providers (Supabase Free, Upstash Free, Render Free, Cloudflare Workers Free, Resend Free) offer $0 tiers with hard caps or service pause rather than automatic overage billing when configured without a credit card.
- **Usage-Limit Monitoring & Alerts:**
  1. **Supabase Free:** `500 MB` DB size, `2` projects max, pauses after 7 days inactivity; monitor in Supabase Dashboard -> **Settings -> Usage**.
  2. **Upstash Free:** `256 MB` max data size, daily/monthly command limit; monitor in Upstash Console -> **Data Browser / Metrics**.
  3. **Render Free:** `750` free instance hours/month, `512 MB` RAM, auto-sleeps after 15m idle (`autoDeploy: false` in `render.yaml` prevents unapproved build usage).
  4. **Cloudflare Workers Free:** `100,000` requests/day, `10 ms` CPU/request, `3 MB` compressed Worker size limit.
  5. **Resend Free:** `100` emails/day, `3,000` emails/month; `onboarding@resend.dev` is restricted to the Resend account owner's email until a custom domain with `SPF`/`DKIM`/`DMARC` is verified.
