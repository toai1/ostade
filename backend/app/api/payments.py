"""Online payments: Chargily checkout status and the trusted webhook.

The webhook is the only place an online payment is treated as real. It verifies
the HMAC signature over the raw body, then switches the plan or marks the
invoice paid. Manual CIB/Edahabia/PayPal confirmation keeps working alongside.
"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user
from app.core.audit import log_audit
from app.core.config import settings
from app.core.database import get_db
from app.core.payments import configured, get_checkout, parse_event, verify_webhook
from app.core.practice import add_activity
from app.models.legal import Invoice, Matter
from app.models.payment import PaymentRequest
from app.models.user import User

router = APIRouter()


@router.get("/config")
async def payment_config():
    return {
        "online_checkout": configured(),
        "mode": (getattr(settings, "CHARGILY_MODE", "test") or "test").lower(),
        "webhook_ready": bool((getattr(settings, "CHARGILY_WEBHOOK_SECRET", "") or "").strip()),
        "methods": ["cib", "edahabia", "paypal"],
    }


@router.get("/status/{checkout_id}")
async def checkout_status(checkout_id: str, current_user: User = Depends(get_current_user)):
    if not configured():
        raise HTTPException(status_code=503, detail="Online checkout is not configured")
    try:
        data = await get_checkout(checkout_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    return {
        "id": data.get("id"),
        "status": data.get("status"),
        "amount": data.get("amount"),
        "currency": data.get("currency") or "DZD",
        "metadata": data.get("metadata") or {},
    }


@router.post("/webhook/chargily")
async def chargily_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    raw = await request.body()
    signature = request.headers.get("signature") or request.headers.get("x-signature")
    if not verify_webhook(raw, signature):
        raise HTTPException(status_code=403, detail="Invalid webhook signature")

    event = parse_event(raw)
    if not event:
        return {"received": True, "ignored": "empty payload"}
    event_type = event.get("type") or ""
    data = event.get("data") or {}
    metadata = data.get("metadata") or {}
    checkout_id = data.get("id") or metadata.get("checkout_id")

    if event_type not in ("checkout.paid", "checkout.completed"):
        return {"received": True, "ignored": event_type or "unknown"}

    kind = (metadata.get("kind") or "").strip().lower()
    if kind == "plan":
        payment_id = metadata.get("payment_id")
        payment = None
        if payment_id:
            payment = (await db.execute(
                select(PaymentRequest).where(PaymentRequest.id == int(payment_id))
            )).scalar_one_or_none()
        if payment is None:
            return {"received": True, "ignored": "payment not found"}
        if payment.status == "confirmed":
            return {"received": True, "ignored": "already confirmed"}
        member = (await db.execute(select(User).where(User.id == payment.user_id))).scalar_one_or_none()
        if member is None:
            return {"received": True, "ignored": "member not found"}
        member.plan = payment.plan
        payment.status = "confirmed"
        payment.confirmed_at = datetime.utcnow()
        payment.confirmed_by = "chargily"
        payment.transaction_reference = checkout_id or payment.transaction_reference
        await log_audit(db, None, "payment.webhook.plan", "payment", payment.id, {"checkout": checkout_id})
        await db.commit()
        return {"received": True, "plan": payment.plan}

    if kind == "invoice":
        invoice_id = metadata.get("invoice_id")
        invoice = None
        if invoice_id:
            invoice = (await db.execute(
                select(Invoice).where(Invoice.id == int(invoice_id))
            )).scalar_one_or_none()
        if invoice is None:
            return {"received": True, "ignored": "invoice not found"}
        if invoice.status == "paid":
            return {"received": True, "ignored": "already paid"}
        invoice.status = "paid"
        invoice.paid_at = datetime.utcnow()
        invoice.payment_method = "chargily"
        invoice.payment_reference = checkout_id or invoice.payment_reference
        if invoice.matter_id:
            matter = (await db.execute(select(Matter).where(Matter.id == invoice.matter_id))).scalar_one_or_none()
            if matter is not None:
                add_activity(
                    db, matter, None, "payment",
                    f"Invoice paid online: {invoice.number} — {invoice.total:.2f} {invoice.currency}",
                )
        await log_audit(db, None, "payment.webhook.invoice", "invoice", invoice.id, {"checkout": checkout_id})
        await db.commit()
        return {"received": True, "invoice": invoice.number}

    return {"received": True, "ignored": "unknown metadata"}
