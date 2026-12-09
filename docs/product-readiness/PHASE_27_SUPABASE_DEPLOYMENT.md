# LeadPilot AI — Phase 27.3 Supabase PostgreSQL 16 Deployment Report

**Date:** 2026-12-09  
**Status:** **`BLOCKED` (Supabase Account & Project Not Provisioned)**

- **Target Plan:** Supabase Free (`500 MB`, pauses after 7d inactivity, no card).
- **Verified Readiness:** Alembic `001`–`010 (head)` verified against Docker PostgreSQL 16 in CI run [`48309299579`](https://github.com/ethicbids-tech/Lead-Pilot-AI/actions/runs/48309299579); `render.yaml` configures `DB_POOL_SIZE="5"`, `DB_MAX_OVERFLOW="10"`, `DB_SSL_REQUIRE="true"`.
- **Blocked:** Live project reference, live TLS connectivity, and live `alembic upgrade head` against Supabase PG 16 remain `NOT VERIFIED / BLOCKED` until the project is created.
