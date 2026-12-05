"""Transactional SMTP email delivery for CallPilot AI (password resets, alerts)."""

from __future__ import annotations

import asyncio
from email.message import EmailMessage
import smtplib

from loguru import logger

from api.constants import (
    ENVIRONMENT,
    SMTP_FROM,
    SMTP_HOST,
    SMTP_PASS,
    SMTP_PORT,
    SMTP_USE_TLS,
    SMTP_USER,
    UI_APP_URL,
)


def _send_smtp_sync(to_email: str, subject: str, body_text: str) -> None:
    msg = EmailMessage()
    msg["From"] = SMTP_FROM
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body_text)

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
        if SMTP_USE_TLS:
            server.starttls()
        if SMTP_USER and SMTP_PASS:
            server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)


async def send_password_reset_email(to_email: str, raw_token: str) -> bool:
    """Deliver password reset link via SMTP. Warns clearly in local dev if SMTP is unconfigured."""
    reset_url = f"{UI_APP_URL.rstrip('/')}/reset-password?token={raw_token}"
    if not SMTP_HOST:
        if ENVIRONMENT in {"local", "test", "testing"}:
            logger.warning(
                "SMTP_HOST is not configured; password reset link for {} not emailed (local dev): {}",
                to_email,
                reset_url,
            )
        else:
            logger.error(
                "SMTP_HOST is not configured in {} environment; cannot email password reset to {}",
                ENVIRONMENT,
                to_email,
            )
        return False

    subject = "Reset your CallPilot AI password"
    body = (
        "Hello,\n\n"
        "We received a request to reset your CallPilot AI password.\n"
        f"Open the link below to set a new password (valid for 1 hour):\n\n"
        f"{reset_url}\n\n"
        "If you did not request this, you can safely ignore this email.\n\n"
        "— CallPilot AI"
    )
    try:
        await asyncio.to_thread(_send_smtp_sync, to_email, subject, body)
        return True
    except Exception as exc:
        logger.error("Failed to send password reset email to {}: {}", to_email, exc)
        return False
