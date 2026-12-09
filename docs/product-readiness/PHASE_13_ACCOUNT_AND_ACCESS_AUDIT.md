# LeadPilot AI — Phase 13 Cloud Account & CLI Discovery Audit

**Date:** 2026-12-09  
**Budget Policy:** Strictly `$0 / ₹0` — no payment cards, no paid plans, no Vercel Hobby.

| Provider | CLI Installed | Auth Status | Target Plan | Payment Card Required? | Commercial SaaS Staging Permitted? | Action Needed |
| --- | --- | --- | --- | --- | --- | --- |
| **GitHub** | `gh` (`C:\Program Files\GitHub CLI\gh.exe`) | **Authenticated** (`ethicbidstechnologies-art`, scopes: `gist, read:org, repo`) | Free | No | Yes | Ready (`origin/master` pushed & CI passing). |
| **Cloudflare** | `wrangler@4.172.1` (local `frontend` devDep via `npx wrangler`) | **Not authenticated** (`wrangler whoami` → `You are not authenticated`; `CLOUDFLARE_API_TOKEN` not set) | Workers Free (`3 MiB` compressed, `10 ms` CPU, 100k req/day) | No (free Workers account) | Yes | Run `npx wrangler login` in browser or create free Cloudflare account. |
| **Supabase** | Not installed (`supabase` missing) | **Not authenticated** (`SUPABASE_ACCESS_TOKEN` not set) | Free PostgreSQL 16 (`500 MB`, pauses after 7d idle) | No | Yes | Create free project in Supabase dashboard & configure `DATABASE_URL` / `DATABASE_URL_SYNC` in Render. |
| **Upstash** | Not installed (`upstash` missing) | **Not authenticated** (`UPSTASH_EMAIL` / `UPSTASH_API_KEY` not set) | Free Redis (256 MB, free command quota) | No (must select Free tier, **not** Pay-as-you-go) | Yes | Create free Redis DB in Upstash console & copy `rediss://` URL into Render. |
| **Render** | Not installed (`render` missing) | **Not authenticated** (`RENDER_API_KEY` not set) | Free Web Service (`512 MB` RAM, sleeps after 15m idle) | No (unless account triggers anti-abuse verification) | Yes (temporary staging only, **not** production) | Connect GitHub repo via Render Blueprint (`render.yaml`) & set `sync: false` env vars. |
| **Resend** | Not installed (`resend` missing) | **Not authenticated** (`RESEND_API_KEY` not set) | Free (`100` emails/day, `3,000`/month) | No | Optional for staging (`onboarding@resend.dev` sends to owner email only) | Optional: create free API key or keep `EMAIL_PROVIDER=console` for initial staging. |

## Discovery Outcome
- Only **GitHub (`gh`)** is currently authenticated.
- **Cloudflare, Supabase, Upstash, Render, and Resend** require user browser login / `$0` account creation before live provisioning can proceed.
- Independent pre-deployment security gate (`PHASE_13_DEPENDENCY_SECURITY_GATE.md`) is complete and cleared for staging.
