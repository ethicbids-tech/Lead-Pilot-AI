# LeadPilot AI — Deployment Guide
**Version 0.3.0 — Ethicbids Technologies**

---

## Architecture Overview

```mermaid
flowchart LR
    Browser["Browser\n(Next.js 15 App)"]
    Frontend["Frontend\nVercel / Next.js Host\nPort 443"]
    Backend["Backend\nFastAPI + Uvicorn\nPort 8000"]
    DB[("PostgreSQL 16\nPort 5432")]
    AI["AI Provider\n(Anthropic / Mock)"]

    Browser --> Frontend
    Frontend --> Backend
    Backend --> DB
    Backend --> AI
```

| Layer | Technology | Hosting |
|---|---|---|
| Frontend | Next.js 15, React 19, TypeScript | Vercel (recommended) or any Node.js host |
| Backend API | FastAPI, Python 3.14, Uvicorn | Railway / Render / Docker |
| Database | PostgreSQL 16 | Supabase / Railway / RDS |
| AI Provider | Anthropic Claude (or Mock) | External SaaS / internal |

---

## Environment Variables

### Backend (`backend/.env`)

| Variable | Required | Description | Example |
|---|---|---|---|
| `DATABASE_URL` | ✅ | Async PostgreSQL URL | `postgresql+asyncpg://user:pass@host:5432/db` |
| `DATABASE_URL_SYNC` | ✅ | Sync URL (Alembic migrations) | `postgresql+psycopg2://user:pass@host:5432/db` |
| `SECRET_KEY` | ✅ | JWT signing key (64+ chars) | `openssl rand -hex 32` |
| `ALGORITHM` | ✅ | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | ✅ | JWT expiry | `30` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | ✅ | Refresh token expiry | `7` |
| `AI_PROVIDER` | ✅ | AI backend | `mock` or `anthropic` |
| `AI_API_KEY` | Conditionally | Required if `AI_PROVIDER=anthropic` | `sk-ant-...` |
| `AI_MODEL` | Optional | AI model name | `claude-3-5-haiku-20241022` |
| `ENVIRONMENT` | ✅ | Deployment environment | `production` |
| `CORS_ORIGINS` | ✅ | Allowed frontend origins | `https://app.yourdomain.com` |
| `APP_NAME` | Optional | App display name | `LeadPilot AI` |
| `APP_VERSION` | Optional | Version string | `0.3.0` |
| `LOG_LEVEL` | Optional | Logging level | `INFO` |
| `MONTHLY_AI_LIMIT_STARTER` | Optional | AI quota for Starter plan | `50` |

### Frontend (`frontend/.env.local`)

| Variable | Required | Description | Example |
|---|---|---|---|
| `NEXT_PUBLIC_API_URL` | ✅ | Backend API base URL | `https://api.yourdomain.com` |
| `NEXT_PUBLIC_APP_NAME` | Optional | App name in browser | `LeadPilot AI` |

> ⚠️ **Never commit `.env` or `.env.local` to version control.** Use `.env.example` as the template.

---

## Database Setup & Migrations

### First deployment

```bash
# 1. Create the database
createdb leadpilot_db

# 2. Set DATABASE_URL_SYNC in backend/.env

# 3. Run all migrations
cd backend
alembic upgrade head

# 4. Verify migration state
alembic current
# Expected: 006_recovery_engine_phase2 (head)
```

### Migration history

| Revision | Description |
|---|---|
| `001` | Initial schema (users, orgs, leads) |
| `002` | Admission pipeline + activity log |
| `003` | Follow-up tasks + escalation |
| `004` | AI generation log + quota tracking |
| `005` | Recovery engine phase 1 (scores) |
| `006` | Recovery engine phase 2 (categories, actions) |
| `007` | Invite hashed tokens (`invited_by_id`, `is_revoked`, indexes) |
| `008` | Invite delivery status (`delivery_status`, `delivery_error`) |
| `009` | Notifications table and `users.notification_preferences` |

### Rollback

```bash
# Roll back one step
alembic downgrade -1

# Roll back to specific revision
alembic downgrade 005
```

---

## Frontend Deployment (Vercel — Recommended)

```bash
# 1. Install Vercel CLI
npm i -g vercel

# 2. From project root
vercel --cwd frontend

# 3. Set environment variable in Vercel dashboard:
#    NEXT_PUBLIC_API_URL = https://api.yourdomain.com

# 4. Deploy to production
vercel --prod --cwd frontend
```

### Build verification

```bash
cd frontend
npm install
npm run type-check   # 0 TypeScript errors
npm run lint         # 0 lint errors
npm run build        # 15/15 static routes compile
```

---

## Backend Deployment

### Option A: Docker (Recommended)

```bash
# 1. Copy and configure environment
cp backend/.env.example backend/.env
# Edit backend/.env with real credentials

# 2. Build production image
docker build --target production -t leadpilot-backend:0.3.0 ./backend

# 3. Run
docker run -d \
  --name leadpilot-backend \
  -p 8000:8000 \
  --env-file ./backend/.env \
  leadpilot-backend:0.3.0

# 4. Run migrations inside container
docker exec leadpilot-backend alembic upgrade head
```

### Option B: Docker Compose (Local / Staging)

```bash
# Start all services (Postgres + Redis + Backend)
docker compose up -d

# Run migrations
docker compose exec backend alembic upgrade head

# Tail logs
docker compose logs -f backend
```

### Option C: Railway / Render / Fly.io

1. Connect your GitHub repo.
2. Set the **root directory** to `backend/`.
3. Set the **build command**: `pip install -r requirements.txt`
4. Set the **start command**: `uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2`
5. Add all environment variables from the table above.
6. After first deploy, run: `alembic upgrade head` via the platform's shell.

---

## CORS Configuration

In `backend/app/core/config.py`, the `cors_origins_list` property splits `CORS_ORIGINS` by comma.

**Development:**
```
CORS_ORIGINS=http://localhost:3000
```

**Production:**
```
CORS_ORIGINS=https://app.yourdomain.com
```

> Never use `*` as the CORS origin in production.

---

## HTTPS & Domain Configuration

| Service | Recommendation |
|---|---|
| Frontend | Vercel provides automatic HTTPS |
| Backend | Use a reverse proxy (Nginx / Caddy) with Let's Encrypt, or Railway/Render managed TLS |
| Database | Use SSL connection string: `?ssl=require` |

### Nginx reverse proxy snippet

```nginx
server {
    listen 443 ssl;
    server_name api.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/api.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.yourdomain.com/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

---

## Health Checks

| Endpoint | Method | Purpose | Expected Response |
|---|---|---|---|
| `GET /health` | Public | Liveness probe | `{"status":"ok","app":"LeadPilot AI"}` |
| `GET /ready` | Public | Readiness probe (DB check) | `{"status":"ready","database":"connected"}` |

**Docker healthcheck** (already configured in `docker-compose.yml`):
```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
  interval: 30s
  timeout: 10s
  retries: 3
```

---

## Seed Data (Demo / Pilot)

```bash
# Seed demo data for pilot institution (non-production only)
cd backend
python -m app.scripts.seed_demo

# Reset and re-seed
python -m app.scripts.seed_demo --reset

# Verify the seed ran correctly
python -m app.scripts.verify_system
```

The seed creates:
- **1 organisation**: Apex Institute of Technology
- **4 users**: Director, Admission Manager, Counsellor, Auditor
- **10 leads**: covering all 8 recovery scenario types

> The seed script **refuses to run** if `ENVIRONMENT=production`.

---

## Backup Strategy

### PostgreSQL

```bash
# Daily backup (cron job)
0 2 * * * pg_dump -U leadpilot leadpilot_db | gzip > /backups/leadpilot_$(date +%Y%m%d).sql.gz

# Restore
gunzip -c /backups/leadpilot_20241201.sql.gz | psql -U leadpilot leadpilot_db
```

**Recommended:**
- Automated daily backups via your hosting platform (Supabase, Railway, AWS RDS)
- 7-day backup retention minimum
- Weekly off-site backup copy

### Application

- Backend is stateless — no local file storage required
- Frontend build artifacts are regenerated on each deployment

---

## Rollback Strategy

### Application rollback

```bash
# Revert to a previous Docker image
docker pull leadpilot-backend:0.2.0
docker stop leadpilot-backend
docker run -d --name leadpilot-backend ... leadpilot-backend:0.2.0
```

### Database rollback

```bash
# Roll back one migration
alembic downgrade -1

# Restore from backup if schema is incompatible
pg_restore -U leadpilot -d leadpilot_db /backups/leadpilot_20241130.sql.gz
```

> Always back up the database before running migrations in production.

---

## Troubleshooting

### Backend fails to start
- Check `DATABASE_URL` is correct and reachable
- Run `alembic upgrade head` before starting the server
- Verify `SECRET_KEY` is set

### Frontend shows API errors
- Verify `NEXT_PUBLIC_API_URL` matches the actual backend URL
- Check CORS_ORIGINS on the backend includes the frontend origin
- Check TLS certificates if behind HTTPS

### AI messages failing
- Verify `AI_PROVIDER=mock` for testing (never requires an API key)
- For Anthropic: verify `AI_API_KEY` is valid and has quota
- Check the monthly AI quota has not been exceeded (see `/api/v1/ai/usage`)

### Migrations fail
- Confirm `DATABASE_URL_SYNC` uses `psycopg2` (synchronous driver for Alembic)
- Run `alembic history` to see the current state
- Check for conflicting heads: `alembic heads`

### Recovery queue is empty
- Run the recovery sweep: `POST /api/v1/recovery/sweep` (admission_manager role)
- Verify leads exist and are not all opted out
- Check recovery scoring: `GET /api/v1/recovery/scores/{lead_id}/explain`

---

*Document version: 0.3.0*  
*Maintained by: Ethicbids Technologies*  
*Last updated: 2026-11-30*
