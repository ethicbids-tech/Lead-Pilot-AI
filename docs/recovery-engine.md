# LeadPilot AI — Phase 2: Admission Recovery Intelligence Engine

**Document Version:** 2.0.0  
**Owner:** Ethicbids Technologies  
**Engine Status:** Production Verified (69/69 Unit & Integration Tests Passing)  

---

## 1. Executive Summary

LeadPilot AI Phase 2 transforms the platform from a reactive educational CRM into an **AI-Powered Admission Recovery & Conversion Intelligence Engine**. In educational admissions, up to 60% of prospective student drop-offs occur due to delayed outreach, unrescheduled counselling sessions, friction during online application completion, or untracked inquiries.

The Admission Recovery Intelligence Engine answers the fundamental question:
> **"Which prospective students should our admissions team contact right now to recover the highest-value admission opportunities before they enroll elsewhere?"**

---

## 2. Core Architectural Principles

1. **Deterministic & Transparent:** Priority scores (0–100) and recovery classifications are computed via explicit, auditable rule sets. Scoring factors are transparently itemized with point contributions and human-readable explanations.
2. **Absolute Opt-Out Compliance:** Any student who requests to stop communications (`is_opted_out = True`) is instantly and irrevocably clamped to a recovery score of `0`, marked ineligible for outreach, and forced into `HEALTHY PIPELINE` / Opted-Out state. Automated or manual recovery outreach attempts are blocked at the API level.
3. **Zero Autonomous Dispatch:** AI generates contextual, personalized recovery copy in English, Tamil, and Bilingual modes exclusively for **human counsellor review and manual sending**. The system never dispatches messages autonomously.
4. **Strict Multi-Tenant Isolation:** All recovery evaluations, queues, actions, and score calculations are isolated by `organisation_id` derived directly from authenticated JWT tokens. No client-supplied tenant identifiers are trusted.
5. **Database-Indexed Performance:** To maintain sub-second response times on large admission cohorts, `recovery_score` and `recovery_category` are persisted on the `leads` table with compound B-tree indexes for fast pagination, sorting, and category slicing.

---

## 3. Recovery Priority Score (0–100)

The **Recovery Priority Score** measures the immediate operational urgency for counselor intervention to salvage an admission opportunity.

### Positive Engagement & Value Factors
| Factor | Score Delta | Trigger Condition |
| :--- | :---: | :--- |
| **Admission Information Baseline** | `+20` | Student submitted inquiry for an active academic course |
| **Recent Student Engagement** | `+15` | Student responded or had recorded outreach within past 5 days |
| **Counselling Attended** | `+20` | Candidate completed a 1-on-1 academic counselling session |
| **Application Started** | `+15` | Candidate began online application or submitted preliminary documentation |
| **Admission Deadline Approaching** | `+15` | Current date is within 14 days of cohort cutoff or intake closure |
| **High Intent History** | `+10` | Lead had previous `Hot` priority or 3+ logged engagement touchpoints |
| **Follow-up Overdue** | `+10` | A scheduled task lapsed without counselor execution |

### Negative Adjustments & Inactivity Penalties
| Penalty | Score Delta | Trigger Condition |
| :--- | :---: | :--- |
| **Unresponsive Outreach** | `-10` | 2 or more consecutive unanswered follow-up attempts |
| **Moderate Inactivity** | `-15` | No inbound or outbound activity for 7 to 14 days |
| **Prolonged Inactivity** | `-25` | Zero activity for more than 14 days |
| **Dropped Status** | `-25` | Pipeline stage marked as `Not Interested` or `Lost` |

*Score is clamped strictly to the range `[0, 100]`.*

---

## 4. Deterministic Recovery Categories

Leads are classified into 7 mutually exclusive recovery categories:

1. `URGENT RECOVERY`  
   Immediate counsellor intervention required. High-intent students with overdue follow-ups, elapsed counselling sessions, or score $\ge 70$.
2. `HIGH PRIORITY`  
   Strong engagement, high academic intent, or high-value courses with recovery score $\ge 50$.
3. `FOLLOW-UP DUE`  
   Scheduled follow-up call, campus visit, or review task has passed its scheduled timestamp.
4. `RE-ENGAGEMENT`  
   Previously active inquiry that has experienced 7+ days of inactivity without a closed stage.
5. `APPLICATION RECOVERY`  
   Candidate reached `Application Started` stage but has not submitted within 3 days.
6. `COUNSELLING RECOVERY`  
   Counselling session was scheduled (`Counselling Scheduled`), but the appointment elapsed without attendance or confirmation.
7. `HEALTHY PIPELINE`  
   Active enquiries progressing normally, newly confirmed admissions, or opted-out leads.

---

## 5. Recovery Workspace (`/recovery`)

The frontend Recovery Workspace provides actionable intelligence for admission counsellors and directors:

- **Executive Summary Indicators:** Real-time counts for Urgent Recovery, Overdue Follow-ups, Re-engagement, Missed Counselling, Application Recovery, and overall Pipeline Health Score.
- **Dynamic Category Pills:** One-click filtering across all 7 recovery categories.
- **Unified Sortable Recovery Queue:** Table displaying Student Name, Program, Phone, Source, Pipeline Stage, Category Badge, Recovery Priority Meter (0–100), Days Inactive, Assigned Counsellor, and Recommended Next Action.
- **Student Recovery Dossier Modal:** Detailed view showing the exact mathematical score factor breakdown (+/- points), activity timeline, scheduled tasks, and dynamically derived factual recommendations.
- **Counselor Action Modal:** Quick actions to assign counselors, schedule recovery calls, log outbound contact, transition pipeline stage (with mandatory drop reasons), or record student opt-outs.
- **AI Recovery Message Modal:** Drafts copy across 9 admission scenarios with 1-click clipboard copy and human approval safeguard.

---

## 6. AI Recovery Message Generator & 9 Scenarios

Grounding prompts in verified lead data avoids hallucinations, false fee discounts, or misleading admission guarantees.

### 9 Supported Admission Scenarios
1. **Initial Enquiry Follow-up (`initial_enquiry`):** Welcoming introductory consultation invitation.
2. **Course Information & Syllabus (`course_info`):** Curriculum modules, faculty highlights, and career roadmaps.
3. **Fee Structure & Payment Options (`fee_structure`):** Official tuition breakdowns, installment options, and financing guidance.
4. **Counselling Invitation (`counselling_invitation`):** 1-on-1 academic counseling invitation (in-person campus visit or online).
5. **Missed Counselling Reschedule (`missed_counselling`):** Empathetic follow-up to reschedule an elapsed appointment.
6. **Application Completion Reminder (`application_completion`):** Document verification and step-by-step submission assistance.
7. **Inactive Lead Re-engagement (`inactive_reengagement`):** Checking if the student is still exploring upcoming intake cohorts.
8. **Admission Deadline Reminder (`deadline_reminder`):** Polite notification regarding cohort seat reservation cutoffs.
9. **Scholarship Information Follow-up (`scholarship_info`):** Institutional merit scholarship evaluation requirements.

### Language Support
- **English (`en`)**
- **Tamil (`ta`):** Natural conversational Tamil tailored for Tamil Nadu educational institutions.
- **Bilingual (`bilingual`):** Formatted English copy followed by Tamil copy separated by a clean divider.

*Every generated message strictly includes an opt-out footer (`Reply STOP to opt out` / `தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்`).*

---

## 7. Database & Backend API Reference

### Migration 006 Schema Additions (`leads` table)
- `is_opted_out` (`BOOLEAN`, default `FALSE`, indexed)
- `opted_out_at` (`TIMESTAMP WITH TIME ZONE`, nullable)
- `recovery_score` (`INTEGER`, default `0`, indexed)
- `recovery_category` (`VARCHAR(50)`, default `'HEALTHY PIPELINE'`, indexed)
- Composite indexes on `(organisation_id, recovery_score)` and `(organisation_id, recovery_category)`

### Backend REST Endpoints
| Method | Endpoint | Description | Role Required |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/recovery/overview` | Summary counts across all 7 categories and pipeline health score | Any authenticated member |
| `GET` | `/api/v1/recovery/queue` | Paginated, filterable, sortable recovery queue | Any authenticated member |
| `GET` | `/api/v1/recovery/leads/{lead_id}` | Detailed student recovery dossier and scoring breakdown | Any authenticated member |
| `GET` | `/api/v1/recovery/analytics` | Category distribution, at-risk courses, and resolution velocity | Any authenticated member |
| `POST` | `/api/v1/recovery/leads/{lead_id}/recommendation` | Dynamic factual recovery recommendation | Any authenticated member |
| `POST` | `/api/v1/recovery/leads/{lead_id}/actions` | Execute counselor recovery action (assign, task, contact, stage, opt-out) | Counsellor or above |
| `POST` | `/api/v1/recovery/leads/{lead_id}/generate-message` | Generate human-reviewed contextual recovery copy | Counsellor or above |

---

## 8. Security & Operational Hardening

- **JWT Tenant Scoping:** All database queries enforce `Lead.organisation_id == current_user.organisation_id`.
- **CSV Formula Injection Sanitization:** Imported spreadsheet fields starting with dangerous formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`) are automatically neutralized by prepending a single quote (`'`).
- **Prompt Injection Defense:** Counselor instructions are sanitized against prompt escape and override tokens.
- **Audit Logging:** Every recovery action, stage change, task scheduling, and AI draft generation logs an immutable `Activity` record.

---

## 9. Verification & Test Summary

The system has been verified through automated unit and integration tests:

```text
============================= 69 passed in 20.85s =============================
- test_recovery_scoring.py: 10 tests (positive factors, negative adjustments, opt-out enforcement, all 7 categories, persistence)
- test_recovery_api.py: 6 tests (overview, queue filtering/pagination, dossier/recommendation, counselor actions/opt-out, 9 AI scenarios & languages, tenant isolation)
- test_recovery_intelligence.py: 7 tests (missed leads, overdue tasks, stalled leads, summary, batch tasks, tenant isolation)
- test_leads.py, test_auth.py, test_organisations.py, test_pipeline_and_followups.py, test_ai_generator.py, test_reporting.py, test_security_and_roles.py: 46 tests
```
Operational verification script `python -m app.scripts.verify_system` runs cleanly with zero warnings or errors.
