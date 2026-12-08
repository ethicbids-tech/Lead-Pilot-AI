# LeadPilot AI — Email Staging Readiness Guide
**Date:** 2026-12-08  
**Live SMTP Verification Status:** **NOT TESTED against live external mailbox** (verified locally via `ConsoleEmailProvider` and mocked `smtplib.SMTP` retry tests).

---

## 1. Required Staging SMTP Configuration

```env
EMAIL_PROVIDER=smtp
SMTP_HOST=smtp-relay.brevo.com   # or your approved SMTP relay
SMTP_PORT=587
SMTP_USERNAME=<SMTP_LOGIN>
SMTP_PASSWORD=<SMTP_SECRET_KEY>
SMTP_FROM_ADDRESS=noreply@yourdomain.com
FRONTEND_URL=https://staging.yourdomain.com
INVITE_EXPIRE_DAYS=7
```

- **TLS:** Port `587` automatically upgrades via `STARTTLS` in `SmtpEmailProvider`.
- **Log Safety:** `SMTP_PASSWORD` is never logged; `ConsoleEmailProvider` redacts `accept_url` in production; `SmtpEmailProvider` logs exception class names only.

## 2. DNS Authentication Records

| Record | Host | Value |
|---|---|---|
| **SPF (TXT)** | `@` | `v=spf1 include:<provider_spf_domain> ~all` |
| **DKIM (TXT/CNAME)** | `<selector>._domainkey` | Provided by SMTP relay dashboard |
| **DMARC (TXT)** | `_dmarc` | `v=DMARC1; p=quarantine; rua=mailto:dmarc@yourdomain.com` |

## 3. Staging Test Mailbox Procedure (No Real Customer Emails)

1. Configure a dedicated internal test mailbox (e.g., `qa-pilot@ethicbids.com`).
2. Sign in to LeadPilot AI staging as the test institution owner.
3. Navigate to `/team` → **Invite Member** → invite `qa-pilot@ethicbids.com` as `counsellor`.
4. Verify:
   - API response returns `email_sent: true` and `delivery_status: "sent"`.
   - Email arrives in `qa-pilot@ethicbids.com` with valid `https://staging.yourdomain.com/invite/accept?token=...` link.
   - Opening the link previews organisation, role, and expiry cleanly.
   - Accepting the invite creates active membership and triggers an `Invitation Accepted` in-app notification for the inviter.
