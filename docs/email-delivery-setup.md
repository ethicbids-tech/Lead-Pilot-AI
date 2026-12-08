# LeadPilot AI — Email & Notification Delivery Setup
**Date:** 2026-12-08  
**Module:** `backend/app/core/email.py`, `backend/app/services/notification_service.py`

---

## 1. Email Provider Architecture

- **Development / Testing (`EMAIL_PROVIDER=console`):**
  - Logs invitation metadata (`to_email`, `org_name`, `role`) via Python `logging`.
  - Never connects to external mail servers.
  - Redacts `accept_url` as `[REDACTED]` if `ENVIRONMENT=production`.
- **Production (`EMAIL_PROVIDER=smtp`):**
  - Uses `smtplib.SMTP` with `STARTTLS` on port `587` and `SMTP_USERNAME` / `SMTP_PASSWORD` authentication.
  - Retries transient failures up to **3 attempts** with incremental backoff (`0.2s * attempt`).
  - Raises `EmailDeliveryError` if all attempts fail; never claims success when delivery fails.

---

## 2. Delivery Status Semantics

`organisation_invites.delivery_status` tracks relay submission state:
- `pending`: Invitation created, relay submission not yet completed.
- `sent`: **Submitted** to the configured email provider/SMTP relay (note: SMTP `250 OK` indicates relay acceptance, **not** guaranteed recipient inbox delivery).
- `failed`: Provider raised `EmailDeliveryError` or unexpected error; `delivery_error` stores the sanitized error summary and the API returns `email_sent=false`.
- `unknown`: Legacy rows or external provider states without confirmation.

---

## 3. Sending Domain DNS Requirements (SPF, DKIM, DMARC)

Before enabling `EMAIL_PROVIDER=smtp` for a custom sending domain (e.g., `noreply@ethicbids.com`):

| Record | Purpose | Example |
|---|---|---|
| **SPF (TXT)** | Authorizes your SMTP relay IP/host | `v=spf1 include:_spf.yourprovider.com ~all` |
| **DKIM (TXT / CNAME)** | Cryptographically signs outgoing emails | Provided by SMTP relay (`selector._domainkey.ethicbids.com`) |
| **DMARC (TXT)** | Alignment policy & reporting (`_dmarc.ethicbids.com`) | `v=DMARC1; p=quarantine; rua=mailto:dmarc@ethicbids.com` |

---

## 4. In-App Notification Verification

Verified in `backend/tests/test_notifications.py`:
- **Deduplication:** `dedupe_key` prevents duplicate notifications for the same `(organisation_id, user_id, dedupe_key)`.
- **User Preferences:** `GET/PATCH /api/v1/notifications/preferences` suppresses disabled types (`followup_reminder`, `overdue_task`, `escalation`, `invitation`).
- **Read State:** `GET /api/v1/notifications` returns `unread_count`; `POST /{id}/read` and `POST /read-all` update read timestamps.
- **Follow-up Integration:** `run_overdue_check_and_escalate` and `POST /api/v1/notifications/sync` create reminders, overdue alerts, and escalation alerts scoped to the organisation and recipient.

---

## 5. Sandbox Limitation Note

- Automated tests verify `ConsoleEmailProvider`, `EmailDeliveryError` failure reporting, and 3-attempt `SmtpEmailProvider` retry logic using a mocked `smtplib.SMTP` transport.
- Live SMTP delivery against an external mailbox must be validated in staging with approved SMTP credentials before pilot launch.
