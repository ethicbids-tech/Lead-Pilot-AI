# LeadPilot AI — Phase 8 Functional Acceptance & Privacy Criteria
**Date:** 2026-12-08

## Functional Acceptance
- Daily lead registration, counsellor allocation, duplicate detection, 11-stage pipeline, follow-ups & overdue sweep, Recovery Intelligence queue, English/Tamil AI drafts, notifications, reports, and team management.

## Privacy & Data Handling
- **Data Minimisation:** Only required enquiry fields (name, phone, optional email, course, source, notes).
- **Access Control & Isolation:** Tenant-scoped queries + counsellor assigned-lead scoping.
- **Consent & Opt-Out:** Absolute block on AI drafts and recovery outreach when `is_opted_out=True`.
- **Retention, Export & Deletion:** Configurable `retention_days`, formula-sanitized CSV/JSON export, member removal & user deactivation (with last-owner protection).
- **Rule:** Use synthetic data (`seed_demo.py`) until formal institutional authorization and privacy safeguards are signed.
