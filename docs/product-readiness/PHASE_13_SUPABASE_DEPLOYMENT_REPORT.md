# LeadPilot AI — Phase 13 Supabase Free (PostgreSQL 16) Deployment Report

**Date:** 2026-12-09  
**Status:** **`BLOCKED` (Account & Project Not Provisioned)**  
**Target Plan:** Supabase Free (`500 MB` DB storage, pauses after 7 days inactivity, no card required)

## 1. Local & CI Compatibility Verified
- **Migration head:** `010 (head)` (`010_invite_delivery_idempotency_key.py`), verified in GitHub Actions run [`48305183843`](https://github.com/ethicbids-tech/Lead-Pilot-AI/actions/runs/48305183843) against PostgreSQL 16 (`Docker Build & PostgreSQL 16 Runtime Acceptance` passed in `1m36s`).
- **Driver & pool configuration (`render.yaml`):** `DB_POOL_SIZE="5"`, `DB_MAX_OVERFLOW="10"`, `DB_SSL_REQUIRE="true"`, `DATABASE_URL` (`postgresql+asyncpg://...` session pooler) & `DATABASE_URL_SYNC` (`postgresql://...` direct connection for Alembic) marked `sync: false`.
- **SQLite guard:** Hosted staging requires explicit `DATABASE_URL` / `DATABASE_URL_SYNC` pointing to PostgreSQL 16 (never SQLite).

## 2. Live Provisioning & Validation Status
- **Account / CLI:** `supabase` CLI not installed; `SUPABASE_ACCESS_TOKEN` and `DATABASE_URL` are `NOT SET`.
- **Blocked Checks:** Live Supabase Free project creation, TLS certificate verification on live endpoint, live `alembic upgrade head` against Supabase PG 16, and live connection-recovery testing remain **`NOT RUN / BLOCKED`** until a Supabase Free project is created.
