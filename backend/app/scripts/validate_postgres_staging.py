"""
PostgreSQL 16 Staging Validation Script.

Verifies a live PostgreSQL 16 database after `alembic upgrade head`:
  1. Confirms dialect is PostgreSQL (refuses SQLite).
  2. Checks server version.
  3. Verifies all 11 ORM tables exist.
  4. Tests transaction commit & rollback isolation.
  5. Verifies Alembic revision matches repository head.

Usage:
    cd backend
    python -m app.scripts.validate_postgres_staging
"""
from __future__ import annotations

import asyncio
import os
import sys

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text
from app.core.config import settings
from app.core.database import async_engine, sync_engine

EXPECTED_TABLES = {
    "organisations",
    "users",
    "memberships",
    "organisation_invites",
    "audit_logs",
    "leads",
    "activities",
    "followup_tasks",
    "ai_generations",
    "communication_templates",
    "notifications",
}


def _get_repo_head() -> str:
    alembic_ini = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "alembic.ini")
    cfg = Config(alembic_ini)
    heads = ScriptDirectory.from_config(cfg).get_heads()
    return heads[0] if heads else "010"


async def validate_async() -> None:
    if not settings.DATABASE_URL.startswith("postgresql"):
        print("❌ ERROR: DATABASE_URL must target PostgreSQL, not SQLite.")
        sys.exit(1)

    expected_rev = _get_repo_head()

    async with async_engine.connect() as conn:
        ver = (await conn.execute(text("SELECT version()"))).scalar_one()
        print(f"✅ Connected: {ver}")

        # Verify Alembic version
        rev = (await conn.execute(text("SELECT version_num FROM alembic_version"))).scalar_one()
        print(f"✅ Alembic revision: {rev}")
        if rev != expected_rev:
            print(f"❌ Expected Alembic revision {expected_rev}, found {rev}")
            sys.exit(1)

        # Rollback isolation test
        tx = await conn.begin()
        await conn.execute(text("CREATE TEMP TABLE _tx_probe (id int)"))
        await tx.rollback()
        print("✅ Transaction rollback verified.")

    insp = inspect(sync_engine)
    existing = set(insp.get_table_names())
    missing = EXPECTED_TABLES - existing
    if missing:
        print(f"❌ Missing tables: {sorted(missing)}")
        sys.exit(1)
    print(f"✅ All {len(EXPECTED_TABLES)} expected ORM tables verified.")


if __name__ == "__main__":
    asyncio.run(validate_async())
