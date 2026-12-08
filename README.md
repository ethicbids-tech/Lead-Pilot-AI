# LeadPilot AI

> **AI-Powered Admission Recovery & Conversion Intelligence SaaS for Indian Educational Institutions**  
> Developed by **Ethicbids Technologies**

---

## Tech Stack

- **Frontend:** Next.js 15, React 19, TypeScript, Tailwind CSS
- **Backend:** FastAPI, Python 3.14.4, SQLAlchemy 2.1.9, Alembic (`001` → `009`)
- **Database:** PostgreSQL 16 (with `aiosqlite` for isolated unit/integration tests)
- **Auth & Security:** HS256 JWT (access + refresh), bcrypt password hashing, active user/membership verification, RBAC (`owner`, `admission_manager`, `counsellor`, `auditor`, `viewer`), rate limiting
- **Email & AI:** Configurable email provider (`console` / `smtp` with retry), pluggable AI provider (`mock` / `anthropic`) with human-in-the-loop approval and opt-out enforcement

---

## Implemented Modules

- **Auth & Multi-Tenant Organisations:** Registration, login, token refresh, tenant-scoped APIs
- **Team & Email Invitations:** SHA-256 hashed invite tokens, expiry, revocation, resend token rotation, delivery status tracking, role changes, activation/deactivation, last-owner protection
- **Lead Management & Pipeline:** CRUD, CSV import with duplicate detection, 11-stage Kanban pipeline, `/leads/[id]` dossier, activity timeline
- **Follow-ups & Notifications:** Scheduled follow-ups, overdue escalation sweep, deduplicated in-app notifications & preferences
- **Recovery Intelligence & AI Assistant:** Explainable recovery scoring, prioritized recovery queue, English / Tamil / Bilingual draft generation with mandatory human review and opt-out enforcement
- **Analytics, Settings & Subscription Quotas:** Executive & counsellor reports, Starter/Growth/Business lead/seat/AI quotas, institution branding/courses/SLA settings, CSV/JSON data export (formula-sanitized)

---

## Local Setup

### Backend
```bash
cd backend
cp .env.example .env
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
cp .env.example .env.local
npm ci
npm run dev
```

### Verification Commands
```bash
# Backend
cd backend && python -m pytest tests/ -v --tb=short
cd backend && python -m alembic heads
cd backend && python -m app.scripts.verify_system

# Frontend
cd frontend && npm run type-check && npm test && npm run lint && npm run build
```

---

## Documentation Index

- [Architecture](file:///e:/ethic%20ai/docs/architecture.md)
- [Phase 5 Final Audit](file:///e:/ethic%20ai/docs/phase5-final-audit.md)
- [Database Operations](file:///e:/ethic%20ai/docs/database-operations.md)
- [Phase 5 Security Release Audit](file:///e:/ethic%20ai/docs/phase5-security-release-audit.md)
- [Email Delivery Setup](file:///e:/ethic%20ai/docs/email-delivery-setup.md)
- [Deployment Guide](file:///e:/ethic%20ai/docs/phase5-deployment-guide.md)
- [Operations Runbook](file:///e:/ethic%20ai/docs/operations-runbook.md)
- [Commercial Readiness](file:///e:/ethic%20ai/docs/commercial-readiness.md)
- [Pilot Onboarding Checklist](file:///e:/ethic%20ai/docs/pilot-onboarding-checklist.md)
- [CI/CD & Release Process](file:///e:/ethic%20ai/docs/ci-cd-release-process.md)
- [Phase 5 Final Release Report](file:///e:/ethic%20ai/docs/phase5-final-release-report.md)
