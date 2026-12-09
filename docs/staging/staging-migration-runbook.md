# LeadPilot AI — Staging Migration Runbook

> **Scope:** Procedure for running Alembic database migrations (`001` through `009`) against a fresh or existing **Supabase PostgreSQL 16** staging database. Do not run migrations against production or without a verified backup.

## 1. Prerequisites

- Supabase PostgreSQL 16 project provisioned.
- Direct connection string (`DATABASE_URL_SYNC`) available locally or from a secure CI runner with IPv6/IPv4 connectivity to `db.<ref>.supabase.co:5432`.
- Local or CI Python environment matching `backend/requirements.txt`.

## 2. Why Direct Connection (`DATABASE_URL_SYNC`)

- `backend/alembic/env.py` reads `settings.sync_database_url` (which normalizes `postgres://` and `postgresql://` to `postgresql+psycopg2://`) and imports `from app.models import Base` so all 11 ORM models are registered.
- Running Alembic over the direct PostgreSQL connection avoids pooler session/advisory-lock issues during DDL execution.
- `render.yaml` intentionally omits `preDeployCommand` so Render Free tier does not fail or skip migrations silently; migrations are run explicitly before/during release.

## 3. Pre-Migration Verification

From `backend/`:

```bash
python -m alembic heads
```

Expected output:
- `009 (head)` (single linear head, no branch divergence).

## 4. Backup Before Migrating (Non-Empty Databases)

If the target staging database already contains data, take a logical backup first using PostgreSQL native `pg_dump` over `DATABASE_URL_SYNC`:

```bash
pg_dump --format=custom --no-owner --no-acl "$DATABASE_URL_SYNC" -f staging_pre_migration.dump
```

## 5. Execute Migrations

Set `DATABASE_URL_SYNC` (and `ENVIRONMENT=staging`, `SECRET_KEY`) in your shell and run:

```bash
cd backend
python -m alembic upgrade head
```

## 6. Post-Migration Checks

1. Confirm current revision matches head:
   ```bash
   python -m alembic current
   ```
   Expected: `009 (head)`.
2. Verify application health and readiness endpoints once the Render backend starts:
   - `GET /health` -> `200 OK`
   - `GET /ready` -> `200 OK` (confirms DB connectivity)
