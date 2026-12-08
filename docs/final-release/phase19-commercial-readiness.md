# Phase 19 — Commercial & Billing Readiness
**Date:** 2026-12-08  
**Status:** Commercial design & server-side quota enforcement ready; **live payments NOT activated**, **pricing NOT market-validated**, **legal drafts NOT counsel-approved**.

- **Proposed Pricing Tiers:** Starter `₹999/mo` (500 leads, 3 seats, 100 AI), Growth `₹1,999/mo` (2,000 leads, 10 seats, 500 AI), Business `₹3,999/mo` (10,000 leads, 50 seats, 2,000 AI).
- **Backend Enforcement:** Verified in `test_subscription_and_settings.py` & `test_ai_generator.py` (lead limits, seat limits, monthly AI limits, downgrade guard).
- **Razorpay Test-Mode Architecture:** Webhook endpoint verifying `X-Razorpay-Signature` HMAC-SHA256, idempotency key tracking on `event.id`, subscription state transitions (`active` → `past_due` grace period → `suspended`), GST invoice generation, and refund/cancellation workflow. Not activated.
- **Legal/Financial Review Required:** ToS, Privacy Policy, DPA, Refund Policy, GST invoicing, and support SLA.
