# LeadPilot AI — API & Frontend Integration Matrix

**Date:** 2026-12-08  
**Scope:** Cross-verification of all **75** `apiClient` calls in `frontend/src/lib/api.ts` against all **79** FastAPI routes in `backend/app/api/v1/*.py` (plus `/health` and `/ready` in `backend/app/main.py`).  
**Result:** **0 broken frontend calls**, **0 missing backend endpoints**, **0 placeholder success responses**.

---

## 1. Authentication & Users (`auth.py`, `users.py`)

| Frontend Method (`api.ts`) | HTTP & Path | Backend Route | Auth / RBAC | Tenant Isolation | UI Error / Loading / Empty States |
| --- | --- | --- | --- | --- | --- |
| `authApi.login` | `POST /api/v1/auth/login` | `auth.py` | Public (rate-limited) | Org membership lookup | Handled in `login-form.tsx` |
| `authApi.register` | `POST /api/v1/auth/register` | `auth.py` | Public (rate-limited) | Creates new org + `owner` | Handled in `register-form.tsx` |
| *(Axios 401 interceptor)* | `POST /api/v1/auth/refresh` | `auth.py` | Refresh JWT | Active user & membership | Redirects to `/login` on fail |
| `authApi.me` | `GET /api/v1/auth/me` | `auth.py` | `get_current_user` | User + active org | Handled in `shell.tsx` |
| `authApi.logout` | `POST /api/v1/auth/logout` | `auth.py` | `get_current_user` | User-scoped | Clears cookies + `localStorage` |
| `usersApi.updateProfile` | `PATCH /api/v1/users/me` | `users.py` | `get_current_user` | Self-only | Handled in `settings/page.tsx` |
| `usersApi.changePassword` | `POST /api/v1/users/me/change-password` | `users.py` | `get_current_user` | Self-only | Handled in `settings/page.tsx` |
| `usersApi.deactivateAccount` | `POST /api/v1/users/me/deactivate` | `users.py` | `get_current_user` (sole-owner guard) | Self-only | Confirmation modal in `settings/page.tsx` |

## 2. Organisations, Team & Invitations (`organisations.py`)

| Frontend Method (`api.ts`) | HTTP & Path | Backend Route | Auth / RBAC | Tenant Isolation |
| --- | --- | --- | --- | --- |
| `orgApi.list` | `GET /api/v1/organisations/me` | `organisations.py` | `get_current_user` | User's memberships only |
| `orgApi.get` | `GET /api/v1/organisations/{orgId}` | `organisations.py` | `get_current_user` | Member check (`403`) |
| `orgApi.create` | `POST /api/v1/organisations` | `organisations.py` | `get_current_user` | Creates org + owner membership |
| `orgApi.update` | `PATCH /api/v1/organisations/{orgId}` | `organisations.py` | `owner` / `admission_manager` | Org member + role check |
| `orgApi.getUsage` | `GET /api/v1/organisations/{orgId}/usage` | `organisations.py` | `get_current_user` | Member check (`403`) |
| `orgApi.updatePlan` | `PATCH /api/v1/organisations/{orgId}/plan` | `organisations.py` | `owner` | Org member + role check |
| `orgApi.exportData` | `GET /api/v1/organisations/{orgId}/export` | `organisations.py` | `owner` / `admission_manager` | Org-scoped CSV/JSON |
| `orgApi.listMembers` | `GET /api/v1/organisations/{orgId}/members` | `organisations.py` | `get_current_user` | Org member check |
| `orgApi.updateMember` | `PATCH /api/v1/organisations/{orgId}/members/{memberId}` | `organisations.py` | `owner` / `admission_manager` (escalation guarded) | Org-scoped |
| `orgApi.removeMember` | `DELETE /api/v1/organisations/{orgId}/members/{memberId}` | `organisations.py` | `owner` / `admission_manager` (last-owner guarded) | Org-scoped |
| `orgApi.invite` | `POST /api/v1/organisations/{orgId}/invites` | `organisations.py` | `owner` / `admission_manager` | Org-scoped + seat quota |
| `orgApi.listInvites` | `GET /api/v1/organisations/{orgId}/invites` | `organisations.py` | `get_current_user` | Org-scoped |
| `orgApi.revokeInvite` | `DELETE /api/v1/organisations/{orgId}/invites/{inviteId}` | `organisations.py` | `owner` / `admission_manager` | Org-scoped |
| `orgApi.resendInvite` | `POST /api/v1/organisations/{orgId}/invites/{inviteId}/resend` | `organisations.py` | `owner` / `admission_manager` | Org-scoped + new idempotency key |
| `orgApi.previewInvite` | `GET /api/v1/organisations/invites/preview` | `organisations.py` | Public (SHA-256 token lookup) | Token-scoped |
| `orgApi.acceptInvite` | `POST /api/v1/organisations/invites/accept` | `organisations.py` | `get_current_user` | Single-use hashed token |

## 3. Leads, Pipeline & Follow-Ups (`leads.py`, `pipeline.py`, `followups.py`)

| Frontend Method (`api.ts`) | HTTP & Path | Backend Route | Auth / RBAC | Tenant Isolation |
| --- | --- | --- | --- | --- |
| `leadsApi.list` | `GET /api/v1/leads` | `leads.py` | `get_current_user` (counsellor scoped) | `organisation_id` filter |
| `leadsApi.get` | `GET /api/v1/leads/{id}` | `leads.py` | `get_current_user` | `organisation_id` check (`403`) |
| `leadsApi.create` | `POST /api/v1/leads` | `leads.py` | `owner` / `admission_manager` / `counsellor` | `organisation_id` + quota |
| `leadsApi.update` | `PATCH /api/v1/leads/{id}` | `leads.py` | `owner` / `admission_manager` / assigned `counsellor` | `organisation_id` check |
| `leadsApi.delete` | `DELETE /api/v1/leads/{id}` | `leads.py` | `owner` / `admission_manager` | `organisation_id` check |
| `leadsApi.assign` | `POST /api/v1/leads/{id}/assign` | `leads.py` | `owner` / `admission_manager` | `organisation_id` check |
| `leadsApi.checkDuplicates` | `POST /api/v1/leads/check-duplicates` | `leads.py` | `get_current_user` | `organisation_id` filter |
| `leadsApi.importCsv` | `POST /api/v1/leads/import-csv` | `leads.py` | `owner` / `admission_manager` | `organisation_id` + 5 MB cap |
| `leadsApi.getActivities` | `GET /api/v1/leads/{leadId}/activities` | `leads.py` | `get_current_user` | `organisation_id` check |
| `pipelineApi.getBoard` | `GET /api/v1/pipeline/board` | `pipeline.py` | `get_current_user` | `organisation_id` filter |
| `pipelineApi.transition` | `POST /api/v1/pipeline/transition` | `pipeline.py` | `owner` / `admission_manager` / assigned `counsellor` | `organisation_id` check |
| `followupsApi.list` | `GET /api/v1/followups` | `followups.py` | `get_current_user` | `organisation_id` filter |
| `followupsApi.summary` | `GET /api/v1/followups/summary` | `followups.py` | `get_current_user` | `organisation_id` filter |
| `followupsApi.create` | `POST /api/v1/followups` | `followups.py` | `owner` / `admission_manager` / `counsellor` | `organisation_id` check |
| `followupsApi.complete` | `POST /api/v1/followups/{taskId}/complete` | `followups.py` | `owner` / `admission_manager` / `counsellor` | `organisation_id` check |
| `followupsApi.reschedule` | `POST /api/v1/followups/{taskId}/reschedule` | `followups.py` | `owner` / `admission_manager` / `counsellor` | `organisation_id` check |
| `followupsApi.runOverdueCheck` | `POST /api/v1/followups/run-overdue-check` | `followups.py` | `owner` / `admission_manager` / `counsellor` | `organisation_id` filter |

## 4. Recovery Intelligence, AI, Notifications & Reports (`recovery.py`, `ai.py`, `notifications.py`, `reports.py`)

| Module | Frontend Methods (`api.ts`) | Backend Routes | Verification |
| --- | --- | --- | --- |
| **Recovery (`recovery.py`)** | `overview`, `queue`, `leadDetail`, `analytics`, `generateRecommendation`, `recordAction`, `generateMessage`, `summary`, `missedLeads`, `overdueTasks`, `stalledLeads`, `counsellingAwaiting`, `generateTasks`, `explainScore`, `recalculateScore` (15 calls) | All 15 `/api/v1/recovery/*` routes | 100% matched; deterministic scoring + opt-out enforced |
| **AI (`ai.py`)** | `generate`, `listMessages`, `editMessage`, `approveMessage`, `getUsage`, `listTemplates`, `createTemplate` (7 calls) | All 7 `/api/v1/ai/*` routes | 100% matched; human approval mandatory + opt-out blocked |
| **Notifications (`notifications.py`)** | `list`, `sync`, `markRead`, `markAllRead`, `getPreferences`, `updatePreferences` (6 calls) | All 6 `/api/v1/notifications/*` routes | 100% matched; user/org-scoped + deduplicated |
| **Reports (`reports.py`)** | `executive`, `funnel`, `sources`, `courses`, `counsellors`, `dropReasons`, `recoveryImpact` (7 calls) | All 6 `/api/v1/reports/*` routes (`executive` + 6 sub-reports = 7 total!) | 100% matched; DB-backed aggregations |

## 5. Backend-Only / Legacy Compatibility Routes (4 of 79)

The remaining 4 backend routes have no frontend callers by design:
1. `GET /api/v1/organisations` — alias of `/organisations/me`.
2. `POST /api/v1/organisations/{org_id}/invite` — legacy compatibility alias (`include_in_schema=False`).
3. `POST /api/v1/organisations/{org_id}/accept-invite` — legacy compatibility alias (`include_in_schema=False`).
4. `GET /api/v1/followups/{task_id}` — direct single-task REST lookup (used in API tests).
