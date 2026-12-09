# LeadPilot AI — Database Architecture

## 1. Engine & Drivers
- **Target Database:** PostgreSQL `16` (`postgres:16-alpine` verified locally at `16.16` and in GitHub Actions).
- **Async Runtime Driver:** `asyncpg==0.31.0` (`postgresql+asyncpg://`, `ssl="require"` when `DB_SSL_REQUIRE=true`, `pool_size=5`, `max_overflow=10`, `pool_pre_ping=True`, `pool_recycle=1800`).
- **Sync Migration Driver:** `psycopg2-binary==2.9.12` (`postgresql+psycopg2://` via `settings.sync_database_url`, `NullPool` in `alembic/env.py`).

## 2. Schema & Migration Chain (`001`–`010`)
- **Single Alembic Head:** `010 (head)` (`010_invite_delivery_idempotency_key.py`, `down_revision = "009"`).
- **Tables (`12` total including `alembic_version`):**
  1. `organisations`
  2. `users`
  3. `memberships` (`uq_membership_org_user`)
  4. `organisation_invites` (including `delivery_status`, `delivery_error`, nullable `delivery_idempotency_key`, `ix_organisation_invites_email`)
  5. `leads`
  6. `activities`
  7. `followup_tasks`
  8. `ai_generations`
  9. `communication_templates`
  10. `notifications`
  11. `audit_logs`
  12. `alembic_version`

## 3. Backup, Restore & Validation
- [pg_backup_restore.sh](file:///e:/ethic%20ai/scripts/pg_backup_restore.sh): Enforces non-destructive safety checks (`bash -n` syntax verified).
- [validate_postgres_staging.py](file:///e:/ethic%20ai/backend/app/scripts/validate_postgres_staging.py): Validates staging PostgreSQL connectivity and schema readiness.
