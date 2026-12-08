#!/usr/bin/env bash
set -euo pipefail

# LeadPilot AI — Staging Backup & Isolated Restore Verification Script
# Never runs against production.

if [[ "${ENVIRONMENT:-development}" == "production" ]]; then
  echo "BLOCKED: Refusing to run restore verification in production."
  exit 1
fi

: "${DATABASE_URL_SYNC:?DATABASE_URL_SYNC must be set}"
: "${RESTORE_TEST_DB_URL:?RESTORE_TEST_DB_URL must be set (pointing to an isolated test DB)}"

if [[ "$RESTORE_TEST_DB_URL" == "$DATABASE_URL_SYNC" ]]; then
  echo "BLOCKED: RESTORE_TEST_DB_URL must be a separate isolated database, not DATABASE_URL_SYNC."
  exit 1
fi

DUMP_FILE="/tmp/leadpilot_staging_$(date +%Y%m%d_%H%M%S).dump"

echo "1. Creating custom-format backup: $DUMP_FILE"
pg_dump "$DATABASE_URL_SYNC" --format=custom --no-owner --no-privileges -f "$DUMP_FILE"

echo "2. Verifying archive integrity"
pg_restore --list "$DUMP_FILE" > /dev/null

echo "3. Restoring into isolated verification database"
pg_restore --dbname="$RESTORE_TEST_DB_URL" --clean --if-exists --no-owner --no-privileges "$DUMP_FILE"

echo "4. Verifying restored alembic_version & table counts"
psql "$RESTORE_TEST_DB_URL" -c "SELECT version_num FROM alembic_version;"
psql "$RESTORE_TEST_DB_URL" -c "SELECT count(*) AS organisations FROM organisations; SELECT count(*) AS leads FROM leads;"

echo "PASS: Backup and isolated restore verified."
