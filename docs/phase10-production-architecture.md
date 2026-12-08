# LeadPilot AI — Phase 10 Production Architecture
**Date:** 2026-12-08  
**Status:** **DESIGNED — Awaiting Approval (Not Deployed)**

| Component | Recommended Production Platform | Est. Monthly Cost (USD) |
|---|---|---|
| **Frontend** | Vercel Pro (`app.leadpilot.in`) | ~$20/mo |
| **Backend** | Render Standard / Railway (`api.leadpilot.in`, Docker `production`) | ~$15–$25/mo |
| **Database** | Managed PostgreSQL 16 (Supabase Pro / RDS Mumbai `ap-south-1`) | ~$25/mo |
| **SMTP** | Amazon SES or Brevo Starter | ~$0–$15/mo |
| **Monitoring** | BetterStack / UptimeRobot + stdout logs (`X-Request-ID`) | ~$0–$10/mo |
| **Estimated Total** | **~$60–$95 / month** (initial production footprint) | — |
