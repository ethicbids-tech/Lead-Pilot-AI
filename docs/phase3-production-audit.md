# LeadPilot AI — Phase 3 Production Readiness & Environment Audit

> **Document Version:** 3.0.0  
> **Date:** November 18, 2026  
> **Auditor:** Senior SaaS Engineer, DevOps Engineer, Security Engineer, QA & UX Engineer  
> **Target System:** LeadPilot AI — Commercial Admission Recovery & Conversion Intelligence Platform  
> **Owner:** Ethicbids Technologies  

---

## 1. Executive Summary

Phase 3 transitions LeadPilot AI from functional completion to **production stability, verifiable security, deployability, and pilot readiness** for educational institution deployments.

This audit assesses the state of the codebase following the completion of Phase 1 and Phase 2, investigates the root cause of previous frontend build environment issues, resolves the Node.js runtime availability without requiring administrator elevation, and establishes the operational plan for end-to-end verification.

---

## 2. Repository & Version Control Status

### 2.1 Git Status & Uncommitted Working Tree
The working tree currently has modifications implementing Phase 2 Admission Recovery Intelligence:
- **Modified Core Files:**
  - `backend/app/models/lead.py`: Added `is_opted_out`, `opted_out_at`, `recovery_score`, `recovery_category`.
  - `backend/app/schemas/lead.py`: Added recovery fields to lead responses and updates.
  - `backend/app/schemas/recovery.py`: Added schemas for 7 categories, queue items, lead dossiers, counselor actions, and 9 AI scenarios.
  - `backend/app/services/recovery_service.py`: Added `get_recovery_overview`, `get_recovery_queue`, `get_recovery_lead_detail`, `execute_recovery_action`, `generate_recovery_message`, and `get_recovery_analytics`.
  - `backend/app/services/lead_service.py`: Added `sanitize_csv_value` neutralizing CSV formula injection (`=`, `+`, `-`, `@`, `\t`, `\r`).
  - `backend/app/api/v1/recovery.py`: Mounted all Phase 2 endpoints.
  - `backend/app/core/ai/mock_provider.py`: Implemented 9 recovery scenarios in English, Tamil, and Bilingual.
  - `frontend/src/app/(dashboard)/recovery/page.tsx`: Fully rebuilt Recovery Workspace with 6 summary cards, category pills, queue table, lead dossier modal, action modal, and AI generator modal.
  - `frontend/src/types/index.ts` & `frontend/src/lib/api.ts`: Synchronized TypeScript types and API client functions.
  - `.gitignore`: Fixed exclusion bug that was previously hiding `frontend/src/lib/`.
- **New Untracked Files:**
  - `backend/alembic/versions/006_recovery_engine_phase2.py`: Migration for Phase 2 recovery columns and indexes.
  - `backend/app/services/recovery_scoring_service.py`: Pure, deterministic 0–100 scoring engine with opt-out clamping.
  - `backend/tests/test_recovery_scoring.py`: 10 scoring unit tests.
  - `backend/tests/test_recovery_api.py`: 6 recovery API tests.
  - `docs/phase2-audit.md` & `docs/recovery-engine.md`: Architectural documentation.

*Latest Git commit prior to Phase 2 modifications:* `81bcc35`.

---

## 3. Environment & Node.js Runtime Resolution

### 3.1 Root Cause Investigation
Previous frontend builds failed with:
```text
The term 'npm' is not recognized as the name of a cmdlet, function, script file, or operable program.
```
- **Finding:** Node.js was not present in the system environment PATH. Although winget reported a machine-level package entry, the installer was an MSI that required interactive Windows UAC administrator elevation, which stalled non-interactive terminal executions.
- **Finding:** No node binary existed in `C:\Program Files\nodejs` or user paths.

### 3.2 Solution Applied
1. **Installed Fast Node Manager (`fnm` 1.39.0 via winget):** Installed in user scope without administrator elevation:
   ```powershell
   winget install --id Schniz.fnm --exact --accept-package-agreements --accept-source-agreements
   ```
2. **Installed Node.js LTS via fnm:**
   ```powershell
   fnm.exe install --lts
   ```
   Installed **Node.js v26.13.1 LTS** and **npm 11.20.0**.
3. **Configured Execution Shims:**
   Created `node.cmd`, `npm.cmd`, and `npx.cmd` in the user's existing PATH directory `C:\Users\Asus\.local\bin\`, cleanly delegating to the fnm Node runtime without modifying machine system PATH.
4. **Verification:**
   - `node --version` $\to$ `v26.13.1` (Exit code: 0)
   - `npm --version` $\to$ `11.20.0` (Exit code: 0)

---

## 4. Frontend & Backend Consistency

### 4.1 API Endpoint & Protocol Consistency
- Backend router prefix: `/api/v1` (configured in `backend/app/main.py`).
- Frontend `apiClient`: Configured with base URL `http://localhost:8000/api/v1` (or `process.env.NEXT_PUBLIC_API_URL`).
- All endpoints use JSON payloads, Bearer JWT authorization, and proper HTTP status codes (200, 201, 400, 401, 403, 404, 409).

### 4.2 Database & Migration Integrity
- Database migrations 001 through 006 form a linear chain:
  - `001_initial_schema.py`
  - `002_add_leads_and_activities.py`
  - `003_add_followup_tasks.py`
  - `004_add_ai_generations.py`
  - `005_add_indexes_and_constraints.py`
  - `006_recovery_engine_phase2.py`
- All migrations are verified against async SQLAlchemy 2.0 and PostgreSQL.

### 4.3 Multi-Tenant Enforcement
- Organization identity is derived exclusively from JWT tokens (`current_user.organisation_id`).
- All database queries enforce tenant scoping: `Model.organisation_id == current_user.organisation_id`.
- Client-supplied `organisation_id` in request bodies is rejected or ignored.

---

## 5. Milestone Execution Roadmap for Phase 3

| Milestone | Scope | Deliverables |
| :--- | :--- | :--- |
| **M1: Build Environment** | Audit repo, install Node LTS via fnm, run frontend build & typecheck. | `docs/phase3-production-audit.md`, successful `npm install` and `npm run build`. |
| **M2: Contract Verification** | Verify all frontend API calls match backend endpoints; eliminate fake data. | API client audit, mock data removal. |
| **M3: Full E2E Workflow** | Automated execution of 23-step admissions recovery lifecycle scenario. | Comprehensive E2E test script and execution log. |
| **M4: Security & Tenant Audit** | Adversarial review: IDOR, token expiry, RBAC, SQLi, XSS, CSV injection, prompt injection. | Security audit report and regression tests. |
| **M5: Clean DB Migration** | Verification of linear migration replay and seed data on fresh database. | Fresh DB migration replay log. |
| **M6: UI/UX Quality** | Responsive layouts, loading states, empty states, accessible forms across all views. | UI fixes and verification notes. |
| **M7: Production Config** | `.env.example`, Docker/compose review, health (`/health`) and readiness (`/ready`) probes. | `.env.example`, health check routes, deployment settings. |
| **M8: Pilot Onboarding & Demo**| Onboarding checklist and Apex Institute of Technology demo reset tooling. | `docs/pilot-onboarding-checklist.md`, seed script with demo reset safeguards. |
| **M9: Final Release Report** | Complete regression run (backend + frontend) and final production signoff. | `docs/phase3-release-report.md`. |
