# LeadPilot AI — Phase 28 Hosted Redis Acceptance

**Date:** 2026-12-10  
**Target Redis:** Upstash Free (`ethic AI`, Singapore, `allowed-jaguar-214059.upstash.io:6379`, TLS `rediss://`)  
**Status:** **`NOT VERIFIED ON RENDER` (Render Service Not Deployed)**

- **Workstation-Verified Against Live Upstash:** `APP_REDIS_PING=True`, `consume_refresh_token` 5-way concurrent replay (`1/5` winner), `revoke_token` & `is_token_revoked` (`True`), `is_rate_limited_async` (`10` allowed / `2` blocked).
- **Render-Hosted Acceptance:** Hosted `PING` via `/ready`, hosted refresh-token replay, hosted rate limiting, and hosted Redis outage fail-closed (`503`) remain **`NOT RUN / BLOCKED`** until Render Free is deployed with `REDIS_URL`.
