# LeadPilot AI — Phase 9 Billing Architecture Specification
**Date:** 2026-12-08  
**Status:** **DESIGNED ONLY — Live Payment Gateway NOT Activated**

## Provider Comparison (Indian B2B SaaS)
- **Razorpay (Recommended for India):** Native UPI AutoPay, e-Mandates, INR cards, GST-compliant invoicing, webhook signature verification (`X-Razorpay-Signature` HMAC-SHA256).
- **Cashfree:** Strong Indian UPI/subscriptions alternative.
- **Stripe:** International cards; India onboarding requires invite/export compliance checks.

## Security Rules
- Never store raw card/UPI credentials in LeadPilot AI.
- Verify webhook HMAC signatures before updating `Organisation.plan` and logging `AuditLog`.
- Handle failed renewals via grace-period flag before downgrading/suspending.
