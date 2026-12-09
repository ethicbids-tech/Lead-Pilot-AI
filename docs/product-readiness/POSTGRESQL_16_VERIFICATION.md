# LeadPilot AI — PostgreSQL 16 Verification Report

**Date:** 2026-12-09  
**Environment:** Windows host (`Python 3.14.4`, `asyncpg==0.31.0`, `psycopg2-binary==2.9.12`) + Docker Desktop `29.5.3` (`postgres:16-alpine`)  
**Status:** **PASS** (Local PostgreSQL `16.16` container; live Supabase TLS/Session Pooler remains **NOT RUN**)

---

## 1. Environment & Container Verification
- **Docker Engine:** `29.5.3` (`DOCKER_INFO_EXIT=0`).
- **Compose PostgreSQL Service:** `leadpilot-postgres` (`postgres:16-alpine`, healthy on `ethicai_leadpilot-net`, port `127.0.0.1:5432`, persistent volume `postgres_data` preserved).
- **Server Version:** `PostgreSQL 16.16 on x86_64-pc-linux-musl, compiled by gcc (Alpine 15.2.0) 15.2.0, 64-bit`.

## 2. Configuration & Driver Inspection
- `backend/app/core/config.py`: `async_database_url` (`postgresql+asyncpg://`, strips `sslmode=require`) and `sync_database_url` (`postgresql+psycopg2://`).
- `backend/app/core/database.py`: `pool_size=5`, `max_overflow=10`, `pool_pre_ping=True`, `pool_timeout=30`, `pool_recycle=1800`, conditional `ssl="require"`, and `await async_engine.dispose()` on shutdown.
- `backend/alembic/env.py`: Registers all `11` ORM models via `from app.models import Base` and runs online migrations with `pool.NullPool`.

## 3. Alembic Migration Chain (`001`–`010`) & Downgrade Verification
- **Fresh Upgrade (`leadpilot_acceptance`):**
  - `python -m alembic upgrade head` (`001` -> `010`, `ALEMBIC_UP_EXIT=0`).
  - `python -m alembic current` -> `010 (head)` (`ALEMBIC_CURR_EXIT=0`).
  - Verified all `12` tables (`activities`, `ai_generations`, `alembic_version`, `audit_logs`, `communication_templates`, `followup_tasks`, `leads`, `memberships`, `notifications`, `organisation_invites`, `organisations`, `users`) and their indexes/constraints.
- **Downgrade & Re-upgrade (`leadpilot_downgrade_test`):**
  - Upgraded fresh DB `001 -> 010`, inserted synthetic `organisations` and `organisation_invites` row (`test@example.edu`), downgraded `010 -> 009` (`delivery_idempotency_key` dropped cleanly, existing row preserved), re-upgraded `009 -> 010` (`delivery_idempotency_key` re-added as nullable `character varying(128)`, row preserved), then dropped `leadpilot_downgrade_test`.

## 4. PostgreSQL 16 Integration & Demo Seed Results
- **Demo Seed (`seed_demo.py`):** Executed twice consecutively against `leadpilot_acceptance` (`PG_SEED_1_EXIT=0`, `PG_SEED_2_EXIT=0`); verified demo login (`director@apex.demo` -> `10` leads, `PG_DEMO_SEED_VERIFIED=True`).
- **Full API E2E (`scratch/run_pg_acceptance.py`, `PG_ACCEPT_EXIT=0`):** Executed via live `uvicorn` (`asyncpg` -> `leadpilot_acceptance`), verifying org registration, invite + resend + accept + RBAC (`403`), lead CRUD + assignment + CSV import + formula-sanitized CSV export, follow-ups, recovery recalculation, bilingual AI + human approval, notifications sync, executive report, and cross-tenant isolation (`403`) -> `PG_INTEGRATION_E2E_PASS=True`.

## 5. PostgreSQL 16 Performance Baseline (`0` Errors Across All 7 Workloads)
> **Note:** Local PostgreSQL `16.16` (`asyncpg` over Docker bridge) and local SQLite (`aiosqlite` in-process) are not directly equivalent environments; SQLite numbers below are prior reference measurements only.

| Workload | PG 16 RPS | PG Avg (ms) | PG P50 (ms) | PG P95 (ms) | PG P99 (ms) | Errors |
| --- | --- | --- | --- | --- | --- | --- |
| `pg_health_10x2` | `612.6` | `3.0` | `3.3` | `3.7` | `3.7` | `0` |
| `pg_leads_list_30x3` | `93.4` | `31.0` | `24.8` | `90.4` | `90.8` | `0` |
| `pg_leads_search_30x3` | `122.5` | `23.9` | `23.1` | `29.6` | `30.6` | `0` |
| `pg_followups_30x3` | `89.9` | `32.8` | `32.4` | `36.7` | `36.7` | `0` |
| `pg_recovery_queue_30x3` | `65.9` | `44.8` | `42.7` | `55.6` | `55.7` | `0` |
| `pg_reports_exec_30x3` | `40.1` | `73.7` | `69.8` | `90.1` | `90.2` | `0` |
| `pg_health_high_60x6` | `876.1` | `5.0` | `5.0` | `7.1` | `7.2` | `0` |

## 6. Remaining External Scope
- **NOT RUN:** Live Supabase PostgreSQL 16 TLS handshake (`ssl="require"`) and Session Pooler validation require cloud provisioning.
