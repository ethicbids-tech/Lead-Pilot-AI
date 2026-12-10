# LeadPilot AI — Phase 27.4 Upstash Redis Deployment Report

**Date:** 2026-12-10  
**Status:** **`REDIS INTEGRATION VERIFIED — HOSTED RENDER DEPLOYMENT PENDING`**  
**Resource:** Upstash Free (`ethic AI`, Singapore, `allowed-jaguar-214059.upstash.io:6379`, TLS `rediss://`, `250 MB` / `500K` commands/month)

## 1. Backend Integration & Hardening
- **Shared TLS client ([redis_client.py](file:///e:/ethic%20ai/backend/app/core/redis_client.py)):** Enforces `ssl_cert_reqs="required"` on `rediss://` URLs, bounded `socket_connect_timeout` / `socket_timeout` (`5.0s`), `health_check_interval=30`, and `retry_on_timeout=True`.
- **Token Store & Rate Limiter ([token_store.py](file:///e:/ethic%20ai/backend/app/core/token_store.py), [rate_limit.py](file:///e:/ethic%20ai/backend/app/core/rate_limit.py)):** Uses `redis.asyncio` with atomic `SET ... NX EX` for refresh-token replay prevention, `pipeline()` sliding window for auth/invite rate limiting, `close_revocation_redis_client()` / `close_rate_limit_redis_client()` on FastAPI `lifespan` shutdown, and `REDIS_FAIL_CLOSED_IN_PRODUCTION=true`.
- **Readiness Endpoint ([main.py](file:///e:/ethic%20ai/backend/app/main.py)):** `/ready` checks `client.ping()` when `REDIS_URL` is set (returning `503` in fail-closed production if unreachable, without exposing `REDIS_URL` or credentials).

## 2. Live Upstash Validation via Application Modules
- `APP_REDIS_PING=True`
- `consume_refresh_token` 5-way concurrent race: `1/5` winner
- `revoke_token` & `is_token_revoked`: `True` / `True`
- `is_rate_limited_async` (`RATE_LIMIT_MAX=10`): `10` allowed, `2` blocked
- Render-hosted verification remains **`PENDING`** until the Render Free Blueprint service is created and `REDIS_URL` is configured in Render's dashboard.
