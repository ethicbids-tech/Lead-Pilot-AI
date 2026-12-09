# Supabase PostgreSQL 16 Setup Guide
1. Create a Supabase project in `ap-south-1` (Mumbai) or `ap-southeast-1` (Singapore).
2. Retrieve two connection strings from **Project Settings → Database**:
   - **Session Pooler (`port 5432`, `asyncpg`)** → set as `DATABASE_URL` on Render (`DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=10`, `DB_SSL_REQUIRE=true`).
   - **Direct Connection (`port 5432`, `psycopg2`)** → set as `DATABASE_URL_SYNC` for Alembic migrations and `pg_dump`.
3. Never use Transaction Pooler (`port 6543`) without setting `DB_STATEMENT_CACHE_SIZE=0`.
4. Run migrations & validation from an authorized local/CI shell:
   ```bash
   cd backend
   alembic upgrade head
   python -m app.scripts.validate_postgres_staging
   ```
