# Resend Transactional Email Setup Guide
1. Verify your sending domain in Resend and configure DNS records:
   - **SPF (TXT)** & **DKIM (TXT)** records provided by Resend
   - **DMARC (TXT)** on `_dmarc.<domain>`: `v=DMARC1; p=quarantine; rua=mailto:dmarc@<domain>`
2. Set Render backend environment variables:
   - `EMAIL_PROVIDER=resend`
   - `RESEND_API_KEY=<secret>`
   - `RESEND_FROM_ADDRESS=LeadPilot AI <noreply@<verified-domain>>`
3. Implementation details (`backend/app/core/email.py`):
   - Async `httpx.AsyncClient`, 3-attempt bounded retry on `429`/`5xx`/network errors, fail-fast on `4xx`.
   - `ConsoleEmailProvider` redacts `accept_url` when `ENVIRONMENT` is not `development`/`testing`.
   - Never test against real student emails; use an internal test mailbox only after approval.
