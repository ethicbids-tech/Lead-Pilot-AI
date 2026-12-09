# LeadPilot AI — Staging Cost and Limitations

> **Scope:** Expected free/starter tier limits, cold-start behaviour, and licensing restrictions for the selected staging providers.

## 1. Provider Tier Summary

| Provider | Role | Selected Staging Tier | Key Limitations & Operational Notes |
| --- | --- | --- | --- |
| **Render** | Backend (`FastAPI`) | Free (`plan: free`, `region: singapore`) | Spins down after 15 minutes of inactivity (~30–60s cold start on next request); 512 MB RAM (`WEB_CONCURRENCY=1`); 750 free instance hours/month; no `preDeployCommand` on Free tier. |
| **Supabase** | PostgreSQL 16 | Free Tier | 500 MB database storage; pauses after 7 days of inactivity; Session Pooler (`port 5432`) recommended for persistent FastAPI (`DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=10`); Direct connection (`db.<ref>.supabase.co:5432`) requires IPv6 or IPv4 add-on if run outside IPv6-capable runners. |
| **Vercel** | Frontend (`Next.js 15.5.29`) | Hobby (staging evaluation only) / **Pro required for commercial** | **Commercial Restriction:** Vercel Hobby Terms prohibit commercial use. Upgrade to **Vercel Pro** (with explicit budget approval) before any commercial, pilot, or customer-facing deployment. |
| **Resend** | Transactional Email | Free Tier | 3,000 emails/month, 100 emails/day; requires custom domain DNS (`SPF`/`DKIM`) verification to send to arbitrary recipient addresses (otherwise restricted to account owner email). |

## 2. Known Staging Trade-Offs

1. **Cold Starts on Render Free:** First API request after idle periods may take 30–60 seconds; frontend `NEXT_PUBLIC_API_URL` requests and health checks should account for this during manual QA.
2. **Pool Sizing:** `DB_POOL_SIZE=5` and `DB_MAX_OVERFLOW=10` (15 max connections per worker with `WEB_CONCURRENCY=1`) stay safely within Supabase Free Session Pooler connection limits.
3. **Resend Retries:** `ResendEmailProvider` performs up to 3 attempts with bounded exponential backoff (`0.5s`, `1.0s`) on `429`/`5xx`/network errors and fails fast on `401`/`422`, returning `email_sent=False` without blocking invitation record creation.
