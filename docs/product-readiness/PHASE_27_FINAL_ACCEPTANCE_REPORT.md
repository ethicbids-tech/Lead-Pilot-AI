# LeadPilot AI — Phase 27 Final Staging Acceptance Report

**Date:** 2026-12-09  
**Final Classification:** **`STAGING BLOCKED — EXTERNAL ACCESS REQUIRED`**  
**Actual Cost:** `$0 / ₹0`

## 20-Point Verification Matrix

| # | Area | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Git & CI | **VERIFIED** | Commit `1cb552a` (`48309299579` — all 3 CI jobs passed). |
| 2 | Backend deployment (Render) | **BLOCKED** | `render.yaml` & Docker CI verified; Render account unauthenticated. |
| 3 | Frontend deployment (Cloudflare) | **BLOCKED** | OpenNext + Wrangler dry-run (`1.18 MiB` gzip) passed; `wrangler whoami` unauthenticated. |
| 4 | PostgreSQL connectivity (Supabase) | **BLOCKED** | Docker PG 16 CI passed; Supabase account not provisioned. |
| 5 | Redis connectivity (Upstash) | **BLOCKED** | `8/8` local security tests pass; Upstash account not provisioned. |
| 6 | Database migrations | **VERIFIED** | Alembic `001`–`010 (head)` verified in Docker PG 16 CI. |
| 7 | Authentication | **VERIFIED WITH LIMITATIONS** | Local Chromium/Firefox/WebKit 10/10 & backend tests pass; hosted HTTPS pending. |
| 8 | CSRF | **VERIFIED WITH LIMITATIONS** | Local unit + 3-browser tests pass; hosted HTTPS pending. |
| 9 | JWT validation | **VERIFIED** | Migrated to `PyJWT[crypto]==2.15.1` (`HS256` allowlist, `9/9` adversarial tests, `pip-audit` `0` vulns). |
| 10 | Refresh-token replay prevention | **VERIFIED WITH LIMITATIONS** | Local atomic & 3-browser replay pass; live Upstash pending. |
| 11 | Tenant isolation | **VERIFIED WITH LIMITATIONS** | Backend & Docker PG 16 CI pass; hosted Org A/B test pending. |
| 12 | RBAC | **VERIFIED WITH LIMITATIONS** | Backend tests pass; hosted verification pending. |
| 13 | Functional workflows | **NOT VERIFIED** | Pending hosted staging deployment. |
| 14 | Email behavior | **VERIFIED WITH LIMITATIONS** | `24/24` mocked tests pass; `EMAIL_PROVIDER=console` initial fallback. |
| 15 | Secrets | **VERIFIED** | `0` leaks in `.next/static/` (`38` files), `0` in tracked files, Docker layer scan passed. |
| 16 | HTTPS | **NOT VERIFIED** | Pending Cloudflare Workers + Render HTTPS endpoints. |
| 17 | Logging | **VERIFIED WITH LIMITATIONS** | Structured backend logging & Docker log-hygiene CI pass; live provider logs pending. |
| 18 | Performance | **NOT VERIFIED** | Hosted checks not run (no deployed URLs). |
| 19 | Cost | **VERIFIED** | `$0 / ₹0` incurred; free-tier limits documented. |
| 20 | Recovery limitations | **VERIFIED** | Free-tier backup/sleep/pause limitations documented. |
