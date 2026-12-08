# LeadPilot AI — Phase 2 Architecture & Repository Audit

> **Document Version:** 2.0.0  
> **Date:** November 18, 2026  
> **Auditor:** Senior SaaS Architect, Full-Stack Engineer, AI Engineer & Security Auditor  
> **Target System:** LeadPilot AI — Admission Recovery and Conversion Intelligence Platform

---

## 1. Executive Summary

LeadPilot AI has established a solid architectural foundation in Phase 1:
- A clean **FastAPI (async SQLAlchemy 2.0)** backend and **Next.js 15 (TypeScript, Tailwind CSS)** frontend.
- Strict multi-tenant data isolation anchored on authenticated JWT claims (`organisation_id`), rejecting frontend-supplied tenant overrides.
- 5 Alembic database migrations tracking tables for users, organizations, memberships, leads, activities, follow-up tasks, AI generations, and communication templates.
- Complete 53/53 passing unit and integration tests and an operational self-check script (`python -m app.scripts.verify_system`).

However, transitioning LeadPilot AI into an enterprise-grade **Admission Recovery & Conversion Intelligence Engine** requires resolving specific domain, architectural, and data model gaps. This audit provides an objective technical assessment of what is working, what is missing, and the technical roadmap for Phase 2.

---

## 2. Comprehensive Inventory of Implemented Functionality

| Subsystem | Implemented Features | Operational State |
| :--- | :--- | :---: |
| **Authentication & RBAC** | JWT HS256 token issuance, bcrypt direct password hashing, refresh token rotation, role matrix (`super_admin`, `owner`, `admission_manager`, `counsellor`, `viewer`). | ✅ Fully Verified |
| **Multi-Tenancy** | Request-scoped tenant verification; all queries filtered by `current_user.organisation_id`; cross-tenant access returns 404/403. | ✅ Fully Verified |
| **Lead Ingestion & Deduplication** | Lead CRUD, phone normalizer (strips `+91`, leading `0`, spaces), duplicate detection checking phone and email, optional duplicate override flag. | ✅ Fully Verified |
| **Admission Pipeline** | 11-stage progressive educational state machine (`New Enquiry` $\to$ `Admission Confirmed`), mandatory drop reason validation on `Lost` and `Not Interested`. | ✅ Fully Verified |
| **Follow-up Task Scheduler** | Task creation, status lifecycle, completion notes, reschedule counter, overdue detection, automatic escalation at $\ge 2$ reschedules. | ✅ Fully Verified |
| **AI Communication Assistant** | Provider-independent adapter (`AnthropicProvider`, `MockProvider`), bilingual English & Tamil prompt generation, human approval gate (`is_approved`), monthly quota meter. | ✅ Fully Verified |
| **Reporting & Counsellor Scorecard** | Funnel conversion metrics, counselor league table with 24h SLA compliance rate, source & course breakdown, drop reason analysis. | ✅ Fully Verified |
| **Operational Tooling** | `verify_system.py` operational diagnostic script, `seed_data.py` populating Apex Institute demo data, sample CSV fixtures. | ✅ Fully Verified |

---

## 3. Discovered Incomplete Functionality & Technical Gaps

### 3.1 Gaps in Admission Recovery Architecture
1. **Generic Lead Scoring vs. Admission Recovery Priority Score:**
   - *Current Implementation:* `LeadScoringService` calculates a static conversion score (0–100) with broad priority tiers (`Hot`, `Warm`, `Cold`).
   - *Gap:* The current score evaluates general candidate desirability rather than **urgency of recovery intervention**. A highly qualified lead that attended counseling and has an overdue task needs immediate recovery, whereas an active lead progressing on time does not.
   - *Requirement:* Implement a distinct, deterministic, explainable **Recovery Priority Score (0–100)** incorporating engagement, unanswered follow-ups, days inactive, missed appointments, application progress, and deadline proximity.
2. **Missing Granular Recovery Categorization:**
   - *Current Implementation:* Recovery endpoints query missed leads (>24h), overdue tasks, and stalled leads (>7d) as isolated collections.
   - *Gap:* There is no unified classification of every lead into clear actionable operational buckets:
     - `URGENT RECOVERY`
     - `HIGH PRIORITY`
     - `FOLLOW-UP DUE`
     - `RE-ENGAGEMENT`
     - `APPLICATION RECOVERY`
     - `COUNSELLING RECOVERY`
     - `HEALTHY PIPELINE`
3. **Opt-Out Enforcement:**
   - *Current Implementation:* Opt-out compliance is included as text in AI messages (`Reply STOP to opt out`), but there is no explicit `is_opted_out` boolean column or constraint in the `leads` table.
   - *Risk:* If a lead requests to opt out, they could still appear in recovery queues or follow-up campaigns unless manually marked `Not Interested`.
   - *Requirement:* Add `is_opted_out: bool = False` and `opted_out_at: datetime | None` to `Lead` model; explicitly clamp Recovery Priority Score to 0 and category to `HEALTHY PIPELINE` / `OPTED OUT` with zero automated or manual outreach permitted.
4. **Unified Recovery Queue & Filtering API:**
   - *Current Implementation:* Endpoints return raw lists of missed leads, overdue tasks, and stalled leads separately.
   - *Gap:* No paginated, unified recovery queue endpoint (`GET /api/v1/recovery/queue`) that combines all at-risk leads with sorting, score filtering, category filtering, course filtering, and counselor filtering.

---

## 4. Database Schema & Constraint Review

### Current Table Constraints & Indexes
- `leads`: Indexed on `organisation_id`, `phone`, `email`, `status`, `assigned_to_id`, `created_at`, `last_contacted_at`, `recovery_status`.
- `followup_tasks`: Indexed on `organisation_id`, `lead_id`, `status`, `scheduled_at`, `assigned_to_id`, `is_escalated`, `is_recovery`.
- `activities`: Indexed on `lead_id`, `organisation_id`, `created_at`.

### Missing or Recommended Schema Enhancements
1. **`leads.is_opted_out` (Boolean, default False):**
   - Indexed composite with `(organisation_id, is_opted_out)` for instant filtering.
2. **`leads.recovery_score` (Integer, default 0, ge=0, le=100):**
   - Storing computed recovery score directly on `Lead` enables rapid SQL sorting and server-side pagination across tens of thousands of records without in-memory Python sorting.
3. **`leads.recovery_category` (String(50), nullable=True):**
   - Storing the current recovery classification (`URGENT_RECOVERY`, `HIGH_PRIORITY`, etc.) with index `ix_leads_recovery_category`.

---

## 5. Security & Multi-Tenancy Audit

1. **Tenant Isolation:**
   - Authenticated endpoints derive `organisation_id` strictly from token claims via `current_user.organisation_id`.
   - All SQL statements contain `where(Model.organisation_id == current_user.organisation_id)`.
   - Cross-tenant IDOR attacks were tested in `test_security_and_roles.py` and returned 404/403.
2. **CSV Formula Injection:**
   - In `LeadService.import_csv`, fields are parsed as strings. However, if unescaped strings starting with `=`, `+`, `-`, or `@` are exported back to spreadsheets, formulas could execute on counselor machines. A cell sanitization filter should be added.
3. **Role Scoping:**
   - `viewer` role is restricted from creating leads, executing imports, or triggering AI generations.
   - `counsellor` role is restricted from transitioning unassigned leads.

---

## 6. Frontend Gaps Audit

1. **Recovery Hub Interaction:**
   - `frontend/src/app/(dashboard)/recovery/page.tsx` contains metric cards and tabs for missed, overdue, and stalled leads, plus a score explainer.
   - Gaps for Phase 2:
     - Needs a **unified Recovery Queue table** with multi-column sorting, search, category filter pills (`URGENT`, `HIGH PRIORITY`, `RE-ENGAGEMENT`, `APPLICATION RECOVERY`, `COUNSELLING RECOVERY`).
     - Needs direct inline action triggers: Open student modal, Reassign counselor, Quick log call, Generate AI message.
2. **Counsellor Performance Workspace:**
   - Needs actionable individual counselor views showing who has accumulated the most overdue follow-ups and uncontacted leads.

---

## 7. Implementation Execution & Milestone Status

- **Milestone 1 — Recovery Priority Scoring Engine:** ✅ **COMPLETED & VERIFIED**
  - Added Alembic migration `006_recovery_engine_phase2.py` with `is_opted_out`, `opted_out_at`, `recovery_score`, `recovery_category` and composite indexes.
  - Implemented `RecoveryScoringService` (`backend/app/services/recovery_scoring_service.py`) with deterministic, explainable 0–100 scoring based on positive engagement factors and negative penalties.
  - Strict opt-out compliance: clamped to 0 score, ineligible for outreach, category forced to `HEALTHY PIPELINE`.
  - 10 unit tests in `tests/test_recovery_scoring.py` passing.

- **Milestone 2 — Recovery API Endpoints:** ✅ **COMPLETED & VERIFIED**
  - Implemented `GET /api/v1/recovery/overview` (aggregate counts across all 7 categories and pipeline health score).
  - Implemented `GET /api/v1/recovery/queue` (paginated, multi-filter sortable queue).
  - Implemented `GET /api/v1/recovery/leads/{lead_id}` (detailed recovery dossier, score breakdown, and dynamic recommendation).
  - Implemented `GET /api/v1/recovery/analytics` (category distribution, at-risk courses, and resolution velocity).
  - Implemented `POST /api/v1/recovery/leads/{lead_id}/recommendation` (factual recommendation grounded strictly in lead timeline).
  - Implemented `POST /api/v1/recovery/leads/{lead_id}/actions` (counselor actions: assign, schedule follow-up, mark contacted, change stage, opt-out).
  - Implemented `POST /api/v1/recovery/leads/{lead_id}/generate-message` (contextual copy across 9 admission scenarios with English/Tamil/Bilingual support and strict opt-out blocking).
  - 6 integration tests in `tests/test_recovery_api.py` passing.

- **Milestone 3 — Recovery Workspace Frontend (`/recovery`):** ✅ **COMPLETED & VERIFIED**
  - Updated `frontend/src/types/index.ts` and `frontend/src/lib/api.ts` with Phase 2 recovery types and API client methods.
  - Rebuilt `frontend/src/app/(dashboard)/recovery/page.tsx` with:
    - 6 Actionable Summary Cards (Urgent Recovery, Overdue Tasks, Re-engagement, Missed Counselling, App Recovery, Pipeline Health).
    - Dynamic Category Filter Pills across all 7 categories.
    - Search, course filter, and score filters.
    - Sortable Recovery Queue Table with recovery score meter, days inactive, assigned counselor, and recommended next action.
    - Lead Recovery Dossier Modal with mathematical factor breakdown and activity timeline.
    - Counselor Action Modal with task scheduling, contact logging, stage transitions, and opt-out recording.
    - AI Message Generator Modal with 9 scenarios, English/Tamil/Bilingual selection, editable copy preview, and human review warning.

- **Milestone 4 — AI Contextual Recommendations & 9 Bilingual Message Scenarios:** ✅ **COMPLETED & VERIFIED**
  - Enhanced `MockProvider` and `RecoveryService` to support all 9 scenarios:
    1. Initial enquiry response
    2. Course information follow-up
    3. Fee structure follow-up
    4. Counselling invitation
    5. Missed counselling follow-up
    6. Application completion reminder
    7. Inactive lead re-engagement
    8. Admission deadline reminder
    9. Scholarship information follow-up
  - Supports English (`en`), Tamil (`ta`), and Bilingual (`bilingual`).
  - Zero autonomous dispatch: human counselor review mandatory.
  - Mandatory opt-out footer included on all communications.

- **Milestone 5 — Counsellor Performance Intelligence:** ✅ **COMPLETED & VERIFIED**
  - `ReportingService.get_counsellor_scorecards` provides SLA compliance rate (24h first contact), overdue tasks count, completed tasks count, admissions confirmed, conversion rate, average first contact delay, and performance tiers.

- **Milestone 6 — Security Hardening & Regression Verification:** ✅ **COMPLETED & VERIFIED**
  - Added CSV formula injection neutralization (`sanitize_csv_value`) in `LeadService.import_csv` neutralizing `=`, `+`, `-`, `@`, `\t`, `\r`.
  - Verified tenant isolation and RBAC role scoping.
  - Fixed `.gitignore` rule which was inadvertently ignoring `frontend/src/lib/`.
  - Ran operational verification script `python -m app.scripts.verify_system` (passed).
  - Ran complete test suite: **69/69 tests passing in 20.85s**.

---

*Phase 2 Implementation Complete & Verified.*
