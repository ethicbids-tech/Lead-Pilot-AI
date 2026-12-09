"""
Email provider abstraction for LeadPilot AI.

Supports:
  - console  (development default — prints to stdout)
  - smtp     (production — requires SMTP_* env vars)

Usage:
    from app.core.email import get_email_provider
    provider = get_email_provider()
    await provider.send_invitation(
        to_email="user@example.com",
        inviter_name="Suresh Kumar",
        org_name="Apex Institute",
        role="counsellor",
        accept_url="https://app.example.com/invite/accept?token=RAW_TOKEN",
    )
"""
from __future__ import annotations

import asyncio
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailDeliveryError(Exception):
    pass


class BaseEmailProvider:
    async def send_invitation(
        self,
        to_email: str,
        inviter_name: str,
        org_name: str,
        role: str,
        accept_url: str,
        idempotency_key: str | None = None,
    ) -> bool:
        raise NotImplementedError

    def _invitation_html(
        self,
        inviter_name: str,
        org_name: str,
        role: str,
        accept_url: str,
    ) -> str:
        role_display = role.replace("_", " ").title()
        return f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"></head>
<body style="font-family:Arial,sans-serif;background:#f8fafc;padding:32px;">
  <div style="max-width:520px;margin:0 auto;background:#fff;border-radius:12px;
              padding:32px;border:1px solid #e2e8f0;">
    <h2 style="color:#1e293b;margin-top:0;">You've been invited to LeadPilot AI</h2>
    <p style="color:#475569;">
      <strong>{inviter_name}</strong> has invited you to join
      <strong>{org_name}</strong> as a <strong>{role_display}</strong>.
    </p>
    <p style="color:#475569;">
      LeadPilot AI is an admission recovery and conversion intelligence platform
      for educational institutions.
    </p>
    <div style="margin:28px 0;">
      <a href="{accept_url}"
         style="display:inline-block;background:#4f46e5;color:#fff;
                padding:12px 28px;border-radius:8px;text-decoration:none;
                font-weight:600;font-size:15px;">
        Accept Invitation
      </a>
    </div>
    <p style="color:#94a3b8;font-size:13px;">
      This invitation expires in 7 days. If you did not expect this invitation,
      you may safely ignore this email.
    </p>
    <hr style="border:none;border-top:1px solid #e2e8f0;margin:24px 0;">
    <p style="color:#cbd5e1;font-size:12px;">
      LeadPilot AI — Ethicbids Technologies
    </p>
  </div>
</body>
</html>
"""

    def _invitation_text(
        self,
        inviter_name: str,
        org_name: str,
        role: str,
        accept_url: str,
    ) -> str:
        role_display = role.replace("_", " ").title()
        return (
            f"{inviter_name} has invited you to join {org_name} "
            f"as a {role_display} on LeadPilot AI.\n\n"
            f"Accept your invitation: {accept_url}\n\n"
            "This invitation expires in 7 days.\n"
        )


class ConsoleEmailProvider(BaseEmailProvider):
    """Development provider — logs invitation details to stdout. Never sends real email."""

    async def send_invitation(
        self,
        to_email: str,
        inviter_name: str,
        org_name: str,
        role: str,
        accept_url: str,
        idempotency_key: str | None = None,
    ) -> bool:
        # Never log raw tokens in staging or production
        safe_url = accept_url if settings.ENVIRONMENT in ("development", "testing") else "[REDACTED]"
        logger.info(
            "[DEV EMAIL] Invitation to=%s org=%s role=%s url=%s",
            to_email,
            org_name,
            role,
            safe_url,
        )
        return True


class SmtpEmailProvider(BaseEmailProvider):
    """Production SMTP provider."""

    def __init__(self) -> None:
        self.host = settings.SMTP_HOST
        self.port = settings.SMTP_PORT
        self.username = settings.SMTP_USERNAME
        self.password = settings.SMTP_PASSWORD
        self.from_address = settings.SMTP_FROM_ADDRESS

    async def send_invitation(
        self,
        to_email: str,
        inviter_name: str,
        org_name: str,
        role: str,
        accept_url: str,
        idempotency_key: str | None = None,
    ) -> bool:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"You've been invited to {org_name} on LeadPilot AI"
        msg["From"] = self.from_address
        msg["To"] = to_email

        msg.attach(
            MIMEText(
                self._invitation_text(inviter_name, org_name, role, accept_url),
                "plain",
                "utf-8",
            )
        )
        msg.attach(
            MIMEText(
                self._invitation_html(inviter_name, org_name, role, accept_url),
                "html",
                "utf-8",
            )
        )

        last_exc: Exception | None = None
        max_attempts = 3
        for attempt in range(1, max_attempts + 1):
            try:
                with smtplib.SMTP(self.host, self.port, timeout=10) as server:
                    server.ehlo()
                    if self.port == 587:
                        server.starttls()
                        server.ehlo()
                    if self.username:
                        server.login(self.username, self.password)
                    server.sendmail(self.from_address, [to_email], msg.as_string())
                return True
            except Exception as exc:
                last_exc = exc
                logger.warning(
                    "SMTP attempt %d/%d failed for %s: %s",
                    attempt,
                    max_attempts,
                    to_email,
                    type(exc).__name__,
                )
                if attempt < max_attempts:
                    await asyncio.sleep(0.2 * attempt)

        logger.error("SMTP delivery failed after %d attempts for %s", max_attempts, to_email)
        raise EmailDeliveryError(
            f"Failed to send invitation email after {max_attempts} attempts: {type(last_exc).__name__}"
        ) from last_exc


class ResendEmailProvider(BaseEmailProvider):
    """Transactional email provider via Resend REST API (https://api.resend.com/emails)."""

    RESEND_ENDPOINT = "https://api.resend.com/emails"

    def __init__(self) -> None:
        self.api_key = settings.RESEND_API_KEY
        self.from_address = settings.RESEND_FROM_ADDRESS

    async def send_invitation(
        self,
        to_email: str,
        inviter_name: str,
        org_name: str,
        role: str,
        accept_url: str,
        idempotency_key: str | None = None,
    ) -> bool:
        if not self.api_key:
            raise EmailDeliveryError("RESEND_API_KEY is not configured")

        payload = {
            "from": self.from_address,
            "to": [to_email],
            "subject": f"You've been invited to {org_name} on LeadPilot AI",
            "html": self._invitation_html(inviter_name, org_name, role, accept_url),
            "text": self._invitation_text(inviter_name, org_name, role, accept_url),
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        max_attempts = 3
        last_error = "Unknown error"
        async with httpx.AsyncClient(timeout=10.0) as client:
            for attempt in range(1, max_attempts + 1):
                try:
                    resp = await client.post(self.RESEND_ENDPOINT, json=payload, headers=headers)
                    if 200 <= resp.status_code < 300:
                        logger.info(
                            "Resend invitation submitted for %s (org=%s)",
                            to_email,
                            org_name,
                        )
                        return True
                    # Do not retry non-rate-limit 4xx client errors
                    if 400 <= resp.status_code < 500 and resp.status_code != 429:
                        last_error = f"Resend API rejected request (HTTP {resp.status_code})"
                        logger.error("Resend rejected invitation for %s: HTTP %d", to_email, resp.status_code)
                        raise EmailDeliveryError(last_error)

                    last_error = f"Resend transient HTTP {resp.status_code}"
                    logger.warning(
                        "Resend attempt %d/%d transient status %d for %s",
                        attempt,
                        max_attempts,
                        resp.status_code,
                        to_email,
                    )
                except EmailDeliveryError:
                    raise
                except Exception as exc:
                    last_error = type(exc).__name__
                    logger.warning(
                        "Resend attempt %d/%d failed for %s: %s",
                        attempt,
                        max_attempts,
                        to_email,
                        last_error,
                    )

                if attempt < max_attempts:
                    await asyncio.sleep(0.2 * attempt)

        logger.error("Resend delivery failed after %d attempts for %s", max_attempts, to_email)
        raise EmailDeliveryError(
            f"Failed to send invitation via Resend after {max_attempts} attempts: {last_error}"
        )


def get_email_provider() -> BaseEmailProvider:
    """Return the configured email provider."""
    provider_name = getattr(settings, "EMAIL_PROVIDER", "console").lower()
    if provider_name == "resend":
        return ResendEmailProvider()
    if provider_name == "smtp":
        return SmtpEmailProvider()
    return ConsoleEmailProvider()
