# LeadPilot AI — PostgreSQL Staging Readiness Guide
**Date:** 2026-12-08  
**PostgreSQL Verification Status:** **NOT TESTED locally** (no PostgreSQL 16 server is running in this Windows sandbox; automated tests execute on SQLite `aiosqlite`). Execute these exact commands on your staging PostgreSQL host before pilot launch.

---

## 1. Create Staging Database & Least-Privilege Role

```sql
CREATE ROLE leadpilot_app WITH LOGIN PASSWORD '<STRONG_GENERATED_PASSWORD>';
CREATE DATABASE leadpilot_staging OWNER leadpilot_app;
\c leadpilot_staging
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

## 2. Configure Connection Strings

```env
DATABASE_URL=postgresql+asyncpg://leadpilot_app:<PASSWORD>@<HOST>:5432/leadpilot_staging?ssl=require
DATABASE_URL_SYNC=postgresql+psycopg2://leadpilot_app:<PASSWORD>@<HOST>:5432/leadpilot_staging?sslmode=require
```

## 3. Apply Migrations & Verify Schema

```bash
cd backend
alembic upgrade head
alembic current
# Expected: 009 (head)
```

Verify tables in `psql`:
```sql
\dt
-- Expected: organisations, users, memberships, organisation_invites, audit_logs,
--           leads, activities, followup_tasks, ai_generations, communication_templates, notifications
```

## 4. Run Integration Checks Against Staging DB

```bash
cd backend
python -m app.scripts.verify_system
```

## 5. Backup (`pg_dump`) & Restore Verification

```bash
# Backup staging database
pg_dump "$DATABASE_URL_SYNC" --format=custom --no-owner --no-privileges -f /tmp/leadpilot_staging.dump

# Create separate restore verification database
createdb -h <HOST> -U <ADMIN_USER> leadpilot_restore_verify

# Restore dump
pg_restore --dbname="postgresql://<ADMIN_USER>:<PW>@<HOST>:5432/leadpilot_restore_verify" \
  --no-owner --no-privileges /tmp/leadpilot_staging.dump

# Verify restored row counts & Alembic revision
psql "postgresql://<ADMIN_USER>:<PW>@<HOST>:5432/leadpilot_restore_verify" \
  -c "SELECT version_num FROM alembic_version; SELECT count(*) FROM organisations;"
```
