# 🚀 LeadPilot AI

> **Intelligent Admission CRM for Indian Educational Institutions**

LeadPilot AI is a B2B SaaS platform that empowers colleges, universities, and coaching institutes across India to capture, nurture, and convert prospective students — powered by AI-driven insights and automation.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | ![Python](https://img.shields.io/badge/Python-3.14-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.136-green) ![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-red) |
| **Frontend** | ![Next.js](https://img.shields.io/badge/Next.js-15-black) ![TypeScript](https://img.shields.io/badge/TypeScript-5-blue) ![Tailwind](https://img.shields.io/badge/Tailwind-3-cyan) |
| **Database** | ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue) via Supabase |
| **Auth** | JWT (HS256) with refresh token rotation |
| **AI** | Anthropic Claude 3.5 Haiku (pluggable provider) |
| **Task Queue** | Celery + Redis *(Milestone 3+)* |
| **Migrations** | Alembic |
| **Testing** | pytest · vitest |

---

## Getting Started

### Prerequisites

- **Python** 3.14+
- **Node.js** 18+
- **PostgreSQL** 16 — hosted via [Supabase](https://supabase.com) (recommended) or local Docker
- `make` (optional, for Makefile shortcuts)

---

### Backend Setup

```bash
# 1. Clone the repository
git clone https://github.com/ethicbids/leadpilot-ai.git
cd leadpilot-ai

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Copy environment template and fill in values
cp backend/.env.example backend/.env

# 4. Install dependencies
pip install -r backend/requirements.txt
# or: make install-backend

# 5. Run database migrations
cd backend
alembic upgrade head
# or (from root): make migrate

# 6. Start the development server
uvicorn app.main:app --reload --port 8000
# or: make dev-backend
```

API docs available at `http://localhost:8000/docs`

---

### Frontend Setup

```bash
# From the repo root
cd frontend

# 1. Copy environment template
cp .env.local.example .env.local
# Edit .env.local and set NEXT_PUBLIC_API_URL=http://localhost:8000

# 2. Install dependencies
npm install

# 3. Start the dev server
npm run dev
# or (from root): make dev-frontend
```

App available at `http://localhost:3000`

---

## Milestone Progress

| Milestone | Description | Status |
|---|---|---|
| **M1** | Foundation — Auth, Orgs, Multi-tenancy | ✅ Complete |
| **M2** | Lead Capture & Pipeline | 🔲 Pending |
| **M3** | AI Lead Scoring & Task Automation | 🔲 Pending |
| **M4** | Communication Hub (Email/WhatsApp) | 🔲 Pending |
| **M5** | Analytics & Reporting Dashboard | 🔲 Pending |
| **M6** | Integrations (Webhooks, Zapier, Sheets) | 🔲 Pending |
| **M7** | Mobile App & Offline Mode | 🔲 Pending |

---

## Module Overview

| # | Module | Description |
|---|---|---|
| 1 | **Auth & Identity** | JWT auth, registration, login, refresh tokens |
| 2 | **Organisation Management** | Multi-tenant orgs, invites, plan management |
| 3 | **User & Role Management** | RBAC with 5 roles: super_admin → viewer |
| 4 | **Lead Capture** | Web forms, CSV import, manual entry |
| 5 | **Pipeline Management** | Kanban stages, custom workflows |
| 6 | **Follow-up & Tasks** | Reminders, escalations, activity log |
| 7 | **AI Scoring & Insights** | LLM-powered lead quality scoring |
| 8 | **Communication Hub** | Email, WhatsApp, SMS templates |
| 9 | **Analytics** | Conversion funnels, cohort reports |
| 10 | **Integrations** | Webhooks, Sheets, external CRMs |

---

## Contributing

This is a proprietary project. External contributions are not accepted. Internal team members should follow the [Development Guide](docs/development-guide.md).

Branch strategy:

```
main          ← stable, tagged releases
develop       ← integration branch
feature/*     ← new features (branch from develop)
fix/*         ← bug fixes
hotfix/*      ← urgent production fixes (branch from main)
```

---

## License

**Proprietary — All rights reserved.**

© 2024 Ethicbids Technologies Pvt. Ltd. Unauthorised copying, modification, or distribution of this software is strictly prohibited.
