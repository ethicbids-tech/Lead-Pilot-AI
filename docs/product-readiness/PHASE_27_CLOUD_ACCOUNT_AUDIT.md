# LeadPilot AI — Phase 27.2 Cloud Account Discovery

**Date:** 2026-12-09  
**Budget Limit:** `$0 / ₹0`

| Provider | CLI / Interface | Auth Status | Target Free Plan | Action Required |
| --- | --- | --- | --- | --- |
| **GitHub** | `gh` (`ethicbidstechnologies-art`) | **Authenticated** | Free | Ready (`1cb552a` pushed, CI `48309299579` green). |
| **Cloudflare** | `npx wrangler` (`4.172.1` in `e:\ethic ai\frontend`) | **Not authenticated** (`wrangler whoami` unauthenticated; `CLOUDFLARE_API_TOKEN` unset) | Workers Free (`3 MiB` gzip, `10 ms` CPU, `100k` req/day) | User must run `npx wrangler login` in `e:\ethic ai\frontend` and complete browser OAuth. |
| **Supabase** | Dashboard / `SUPABASE_ACCESS_TOKEN` | **Not authenticated** (`DATABASE_URL` unset) | Free PG 16 (`500 MB`, pauses after 7d idle, no card) | Create Free PG 16 project in Supabase dashboard (`singapore` if available). |
| **Upstash** | Console / `UPSTASH_API_KEY` | **Not authenticated** (`REDIS_URL` unset) | Free Redis (`256 MB`, TLS `rediss://`, no card / no Pay-as-you-go) | Create Free Redis database in Upstash console. |
| **Render** | Dashboard / `RENDER_API_KEY` | **Not authenticated** | Free Web Service (`512 MB` RAM, `singapore`, Docker) | Connect `ethicbids-tech/Lead-Pilot-AI` Blueprint (`render.yaml`) & set `sync: false` env vars. |
| **Resend** | Optional | **Not authenticated** (`RESEND_API_KEY` unset) | Optional Free (`100/day`) | Keep `EMAIL_PROVIDER=console` for initial staging. |
