# LeadPilot AI — Phase 8 Institutional Onboarding Guide
**Date:** 2026-12-08

1. Provision institution account & configure courses, branding tagline, primary AI language (`en`/`ta`/`bilingual`), and SLA hours in `/settings`.
2. Invite Admission Manager, Counsellors, and Auditor via `/team` (`POST /api/v1/organisations/{org_id}/invites`).
3. Verify each member accepts via `/invite/accept?token=...`.
4. Import initial student enquiries via CSV in `/leads` (duplicate phone/email auto-detected).
5. Support & escalation contact: `dev@ethicbids.com` / `success@ethicbids.com` (include `X-Request-ID` header on error reports).
