# LeadPilot AI — Digital Personal Data Protection (DPDP) Act, 2023 Gap Assessment

> **Disclaimer:** This is an engineering gap assessment only and does **not** constitute legal advice or legal compliance certification.

## 1. Personal Data Processed
- **Prospective Student / Lead Data:** Name, phone, alternate phone, email, course interest, source, counselling notes, follow-up history, and AI-assisted message drafts.
- **Institution Staff Data:** Name, work email, bcrypt password hash, role, and audit logs.

## 2. Control Status & Remaining Legal/Product Gaps
| DPDP Area | Current Engineering State | Gap Before Commercial Onboarding |
| --- | --- | --- |
| **Notice & Consent** | No public Privacy Policy / consent capture notice in lead import or forms | Publish institution-facing Privacy Notice, ToS, and consent recording fields |
| **Data Minimisation** | Scoped CRM fields (`LeadCreate`) and tenant isolation | Document retention schedules per institution |
| **Opt-Out / Withdrawal** | `is_opted_out` flag enforced on AI message generation | Add student-facing opt-out tracking & audit proof workflow |
| **Data Principal Rights (Access/Erasure)** | `GET /{org_id}/export` (JSON/CSV), soft lead delete, user deactivation | Implement full hard-delete / anonymization workflow for erasure requests |
| **Subprocessors** | Target stack: Render, Supabase, Vercel, Resend, Anthropic | Execute DPAs and publish subprocessor disclosures |
| **Children's Data (<18 yrs)** | Prospective college/coaching applicants may be minors | Legal review for verifiable parental consent where applicable under DPDP rules |
| **Breach Notification** | Structured logging + `X-Request-ID`, no external SIEM/alerting | Define CERT-In / Data Protection Board breach notification SLAs and alerting |
