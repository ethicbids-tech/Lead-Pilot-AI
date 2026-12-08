# LeadPilot AI — Phase 7 Staging Architecture
**Date:** 2026-12-08  
**Target Region:** India / Asia-Pacific (`ap-south-1` Mumbai or `ap-southeast-1` Singapore)

---

## 1. Cost-Conscious Staging Architecture Evaluation

| Layer | Option | Current Tier Notes | Recommendation |
|---|---|---|---|
| **Frontend** | **Vercel** | Free Hobby tier supports Next.js 15 non-commercial staging; Pro ($20/mo) required for commercial team use | Recommended for staging & pilot |
| **Backend** | **Render / Railway** | Render Starter ($7/mo) avoids free-tier spin-down sleep; Railway usage-based (~$5–$10/mo) | **Render Starter** or **Railway** using `backend/Dockerfile` (`target: production`) |
| **Database** | **Supabase / Neon PostgreSQL 16** | Free tiers have storage/compute pause limits (e.g., Supabase 500 MB, Neon compute limits); paid tiers (~$19–$25/mo) recommended for active pilot | **Supabase / Neon** (Mumbai/Singapore region) |
| **Email (SMTP)** | **Brevo / Zoho / Amazon SES** | Brevo free tier (300 emails/day) sufficient for staging & small pilot | **Brevo** for staging; **SES / Postmark** for production |
| **Monitoring** | `/health`, `/ready`, stdout logs, BetterStack/UptimeRobot | Free HTTP polling (5-min interval) | Zero-cost monitoring for staging |

> **Note:** No external infrastructure has been provisioned or purchased.
