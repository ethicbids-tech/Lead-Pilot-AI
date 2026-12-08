# LeadPilot AI — Database Operations & PostgreSQL Readiness
**Date:** 2026-12-08  
**Engine:** PostgreSQL 16 (asyncpg + psycopg2 for Alembic)

---

## 1. Connection & Pooling Configuration

Defined in `backend/app/core/database.py`:
- **Async Engine (`asyncpg`):** `pool_pre_ping=True`, `pool_size=10`, `max_overflow=20`, `pool_timeout=30`, `pool_recycle=1800`.
- **Sync Engine (`psycopg2` for Alembic):** `pool_pre_ping=True`, `pool_timeout=30`, `pool_recycle=1800`.
- **Transaction Boundaries:** `get_async_db()` yields a session, commits on clean request completion, rolls back on unhandled exception, and closes in `finally`.

---

## 2. Migration Chain (`001` → `009`)

| Revision | Down Revision | Summary |
|---|---|---|
| `001` | `<base>` | `organisations`, `users`, `memberships`, `organisation_invites`, `audit_logs` |
| `002` | `001` | `leads`, `activities` |
| `003` | `002` | `followup_tasks` + pipeline stage support |
| `004` | `003` | `ai_generations`, `communication_templates` |
| `005` | `004` | Recovery intelligence schema additions |
| `006` | `005` | Recovery engine Phase 2 columns |
| `007` | `006` | `organisation_invites.invited_by_id`, `is_revoked`, org/email indexes |
| `008` | `007` | `organisation_invites.delivery_status`, `delivery_error` |
| `009` | `008` | `notifications` table, `users.notification_preferences` |

### Fresh Database Migration Procedure
```bash
cd backend
alembic upgrade head
alembic current
# Expected: 009 (head)
```

---

## 3. Tenant Isolation & Row-Level Security (Accurate Assessment)

- **Application-Layer Enforcement:** Every tenant-scoped service (`LeadService`, `PipelineService`, `FollowupService`, `AIService`, `RecoveryService`, `NotificationService`, `OrganisationService`, `ReportingService`) filters queries by `organisation_id` derived from the verified JWT / active `Membership` record.
- **PostgreSQL RLS Status:** Migration `001` enables RLS on `memberships` and `audit_logs` with permissive `USING (true)` policies (`allow_all_memberships`, `allow_all_audit_logs`). Other tenant tables do not have RLS policies.
- **Conclusion:** Tenant isolation is enforced in the **FastAPI application layer**, not by database-level RLS. The application database role should be restricted to least-privilege DML (`SELECT, INSERT, UPDATE, DELETE`) on the application schema rather than superuser in production.

---

## 4. Backup & Restore Procedures

### Daily Backup
```bash
pg_dump "$DATABASE_URL_SYNC" --format=custom --no-owner --no-privileges \
  -f "/backups/leadpilot_$(date +%Y%m%d_%H%M%S).dump"
```

### Restore Verification (Staging / Recovery)
```bash
createdb leadpilot_restore_test
pg_restore --dbname=leadpilot_restore_test --no-owner --no-privileges \
  /backups/leadpilot_YYYYMMDD_HHMMSS.dump
alembic -x db_url=postgresql+psycopg2://... current
```

### Verification Scope Note
- Local automated tests verify full ORM schema creation and teardown against in-memory SQLite (`aiosqlite`) on every pytest run.
- Live PostgreSQL 16 execution of `alembic upgrade head` is required in the staging/production environment before pilot launch (no live PostgreSQL server is running in this local Windows sandbox).
