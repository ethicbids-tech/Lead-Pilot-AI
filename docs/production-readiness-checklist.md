# LeadPilot AI — Production Readiness Checklist
**Version:** 0.4.0 — Ethicbids Technologies

## Infrastructure & Configuration
- [x] `backend/requirements.txt` pins reproducible dependencies (`sqlalchemy==2.1.9`)
- [x] `backend/.env.example` and `frontend/.env.example` contain placeholders only (no real secrets)
- [x] `GET /health` liveness probe and `GET /ready` DB readiness probe active
- [x] `/docs`, `/redoc`, and `/openapi.json` disabled automatically when `ENVIRONMENT=production`
- [x] Startup security check logs warnings if default `SECRET_KEY` or wildcard CORS is used in production
- [x] Multi-stage non-root `backend/Dockerfile` and `docker-compose.yml` verified

## Database & Migrations
- [x] Linear Alembic chain `001` → `009 (head)` verified with `alembic heads`
- [x] Fresh schema creation verified via SQLAlchemy test suite on every test run
- [ ] Run `alembic upgrade head` against target PostgreSQL 16 instance before launch
- [ ] Configure automated daily `pg_dump` backups (see `docs/deployment.md`)

## Security & Compliance
- [x] JWT auth, bcrypt hashing, and refresh token rotation verified
- [x] Multi-tenant isolation and RBAC (`super_admin`, `owner`, `admission_manager`, `counsellor`, `auditor`, `viewer`) verified
- [x] Hashed invitation tokens (`SHA-256`), expiry, revocation, and token rotation verified
- [x] Last-owner protection enforced on member updates, removal, and account deactivation
- [x] CSV formula injection sanitization enforced on data export
- [x] Opt-out compliance enforced across recovery scoring and AI message generation
- [x] Human-in-the-loop approval enforced (no autonomous student messaging)

## Before Going Live (Operator Actions)
- [ ] Generate unique 64-char `SECRET_KEY` (`openssl rand -hex 32`)
- [ ] Set `ENVIRONMENT=production`, `EMAIL_PROVIDER=smtp`, and valid `SMTP_*` credentials
- [ ] Restrict `CORS_ORIGINS` to the production frontend HTTPS origin only
- [ ] Set `FRONTEND_URL` to the production frontend HTTPS URL for email invite links
- [ ] Confirm `AI_PROVIDER=anthropic` and valid `AI_API_KEY` (or `mock` for dry-run pilot)
