"""Outbound notification outbox (email / WhatsApp).

Nothing is silently dropped. Every message is written to ``notification_outbox``
first; if a provider is configured it is sent immediately, otherwise the row
stays queued with a precise reason. That makes the demo work offline while a
hosted deployment only needs environment variables to start delivering.
"""
from __future__ import annotations

import asyncio
import smtplib
import ssl
from datetime import datetime
from email.message import EmailMessage
from typing import Optional

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.legal import NotificationOutbox


def _smtp_ready() -> bool:
    return bool((getattr(settings, "SMTP_HOST", "") or "").strip())


def _whatsapp_ready() -> bool:
    return bool(
        (getattr(settings, "WHATSAPP_TOKEN", "") or "").strip()
        and (getattr(settings, "WHATSAPP_PHONE_ID", "") or "").strip()
    )


def _send_email_sync(recipient: str, subject: str, body: str) -> None:
    host = (settings.SMTP_HOST or "").strip()
    port = int(getattr(settings, "SMTP_PORT", 587) or 587)
    username = (getattr(settings, "SMTP_USER", "") or "").strip()
    password = getattr(settings, "SMTP_PASSWORD", "") or ""
    sender = (getattr(settings, "SMTP_FROM", "") or username or "no-reply@ostade.local").strip()
    use_tls = bool(getattr(settings, "SMTP_TLS", True))

    message = EmailMessage()
    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)

    if port == 465:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(host, port, context=context, timeout=15) as server:
            if username:
                server.login(username, password)
            server.send_message(message)
    else:
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.ehlo()
            if use_tls:
                server.starttls(context=ssl.create_default_context())
                server.ehlo()
            if username:
                server.login(username, password)
            server.send_message(message)


async def _send_whatsapp(recipient: str, body: str) -> None:
    phone_id = (settings.WHATSAPP_PHONE_ID or "").strip()
    token = (settings.WHATSAPP_TOKEN or "").strip()
    number = "".join(ch for ch in (recipient or "") if ch.isdigit())
    if not number:
        raise ValueError("No valid phone number")
    url = f"https://graph.facebook.com/v20.0/{phone_id}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": number,
        "type": "text",
        "text": {"body": body[:4000]},
    }
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            url,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json=payload,
        )
    if response.status_code >= 400:
        raise RuntimeError(f"WhatsApp API {response.status_code}: {response.text[:300]}")


async def queue(
    db: AsyncSession,
    user_id: Optional[int],
    channel: str,
    recipient: Optional[str],
    subject: str,
    body: str,
    entity: Optional[str] = None,
    entity_id: Optional[int] = None,
) -> NotificationOutbox:
    row = NotificationOutbox(
        user_id=user_id,
        channel=(channel or "email").lower(),
        recipient=(recipient or "").strip() or None,
        subject=(subject or "")[:300],
        body=body,
        status="queued",
        entity=entity,
        entity_id=entity_id,
    )
    db.add(row)
    return row


async def deliver(row: NotificationOutbox) -> NotificationOutbox:
    """Try to deliver one queued row and record the outcome."""
    if row.status != "queued":
        return row
    channel = (row.channel or "").lower()

    if channel == "email":
        if not row.recipient:
            row.status = "failed"
            row.error = "No recipient address"
            return row
        if not _smtp_ready():
            row.error = "SMTP is not configured; message kept in the outbox"
            return row
        try:
            await asyncio.wait_for(
                asyncio.to_thread(_send_email_sync, row.recipient, row.subject or "Ostade", row.body or ""),
                timeout=25,
            )
            row.status = "sent"
            row.provider = "smtp"
            row.sent_at = datetime.utcnow()
            row.error = None
        except Exception as exc:
            row.status = "failed"
            row.error = str(exc)[:500]
        return row

    if channel == "whatsapp":
        if not row.recipient:
            row.status = "failed"
            row.error = "No phone number"
            return row
        if not _whatsapp_ready():
            row.error = "WhatsApp Cloud API is not configured; message kept in the outbox"
            return row
        try:
            await _send_whatsapp(row.recipient, row.body or "")
            row.status = "sent"
            row.provider = "whatsapp_cloud"
            row.sent_at = datetime.utcnow()
            row.error = None
        except Exception as exc:
            row.status = "failed"
            row.error = str(exc)[:500]
        return row

    # inapp / sms are recorded for the UI and integrations.
    row.error = "No provider configured for this channel"
    return row


async def deliver_pending(db: AsyncSession, limit: int = 25) -> dict:
    rows = (await db.execute(
        select(NotificationOutbox)
        .where(NotificationOutbox.status == "queued")
        .order_by(NotificationOutbox.id.asc())
        .limit(max(1, min(limit, 100)))
    )).scalars().all()
    for row in rows:
        await deliver(row)
    await db.commit()
    return {
        "processed": len(rows),
        "sent": sum(1 for row in rows if row.status == "sent"),
        "failed": sum(1 for row in rows if row.status == "failed"),
        "queued": sum(1 for row in rows if row.status == "queued"),
    }
