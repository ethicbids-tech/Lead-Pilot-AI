# LeadPilot AI — Phase 5 End-to-End Validation
**Date:** 2026-12-08

---

## Automated Workflow Coverage

| Workflow | Covered By | Scope Verified |
|---|---|---|
| **Workflow A — Institution Onboarding** | `test_invitations.py` (`test_01`–`test_19`), `test_team_and_account.py` | Owner registration, org settings, manager/counsellor invite, email dispatch status, preview, acceptance, membership & RBAC enforcement |
| **Workflow B — Admission Management** | `test_full_admission_workflow.py`, `test_leads.py`, `test_pipeline_and_followups.py`, `test_recovery_api.py` | Lead CRUD, CSV import, duplicate detection, counsellor assignment, 11-stage pipeline, follow-ups, overdue sweep, recovery queue & scoring, EN/TA/bilingual AI drafts, human approval, admission confirmation, executive analytics |
| **Workflow C — Tenant Isolation** | `test_security_and_roles.py`, `test_leads.py`, `test_reporting.py`, `test_invitations.py` | Cross-tenant lead read/write blocked (`403`/`404`), cross-tenant reporting & recovery blocked, cross-tenant invite & member management blocked (`403`) |
| **Workflow D — User Lifecycle** | `test_team_and_account.py`, `test_security_and_roles.py` (`test_member_deactivation_and_user_deactivation_revoke_jwt_immediately`) | Member join, role update, deactivation (immediate JWT revocation `403`), reactivation, membership removal, last-owner protection (`409`), audit history |
| **Workflow E — Opt-Out Protection** | `test_full_admission_workflow.py`, `test_recovery_scoring.py`, `test_ai_generator.py` | Opt-out action sets `recovery_score=0`, blocks AI generation (`422`/`400`), updates recommended action, records activity/audit |

---

## Staging / Browser E2E Note
- Backend API workflows A–E are 100% automated and verified via `pytest`.
- `@playwright/test` is listed in `frontend/package.json` `devDependencies`, but no Playwright browser specs are configured in this repository; UI routes were verified via TypeScript (`tsc --noEmit`), Vitest (`4/4`), ESLint, and Next.js production build (`next build`).
