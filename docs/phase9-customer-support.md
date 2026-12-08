# LeadPilot AI — Phase 9 Customer Support & Operations
**Date:** 2026-12-08

- **Support Channel:** `dev@ethicbids.com` / `success@ethicbids.com`
- **Ticket Categories:** Onboarding & CSV Import, Invitations & RBAC, Recovery & AI Drafts, Billing & Plan Quotas, Security & Privacy.
- **Incident Priorities & SLA Targets:**
  - **P1 (Outage / Security):** 1h response, 4h mitigation
  - **P2 (Workflow degraded):** 4h response, 1 business day fix
  - **P3 (General / How-to):** 1 business day response
- **Cancellation & Offboarding:** Export tenant data (`GET /organisations/{id}/export?format=csv|json`), revoke team access, retain audit trail per DPA before deletion.
