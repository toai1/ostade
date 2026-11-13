"""Plans and manual payment verification.

The desktop app works entirely offline: instead of calling a card gateway the
member creates a payment request, pays with CIB, Edahabia or PayPal quoting the
generated reference, and an administrator confirms the payment. Confirmation
switches the member's plan on immediately.
"""

import os
import secrets
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user
from app.core.audit import log_audit
from app.core.config import settings
from app.core.database import get_db
from app.core.payments import configured as checkout_configured, create_checkout
from app.core.plans import TRIAL_DAYS, effective_plan, trial_active, trial_days_left
from app.core.security import is_admin
from app.models.payment import PaymentRequest
from app.models.user import User

router = APIRouter()

PLANS = {
    "free": {
        "id": "free",
        "price": 0,
        "currency": "DZD",
        "max_file_mb": 10,
        "daily_conversions": 5,
        "ocr_pages_month": 10,
    },
    "pro": {
        "id": "pro",
        "price": 2000,
        "currency": "DZD",
        "usd_approx": 19,
        "max_file_mb": 2048,
        "daily_conversions": None,
        "ocr_pages_month": None,
    },
    "enterprise": {
        "id": "enterprise",
        "price": 5000,
        "currency": "DZD",
        "usd_approx": 49,
        "max_file_mb": 15360,
        "daily_conversions": None,
        "ocr_pages_month": None,
    },
}

PAID_PLANS = ("pro", "enterprise")
METHODS = ("cib", "edahabia", "paypal")
OPEN_STATUSES = ("pending", "submitted")

REFERENCE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _iso(value):
    return value.isoformat() if value else None


def payment_public(payment: PaymentRequest) -> dict:
    return {
        "id": payment.id,
        "reference": payment.reference,
        "plan": payment.plan,
        "method": payment.method,
        "amount": payment.amount,
        "currency": payment.currency or "DZD",
        "status": payment.status,
        "transaction_reference": payment.transaction_reference,
        "note": payment.note,
        "admin_note": payment.admin_note,
        "created_at": _iso(payment.created_at),
        "updated_at": _iso(payment.updated_at),
        "submitted_at": _iso(payment.submitted_at),
        "confirmed_at": _iso(payment.confirmed_at),
    }


def _admin_key() -> str:
    return (
        os.environ.get("BILLING_ADMIN_KEY")
        or getattr(settings, "BILLING_ADMIN_KEY", "")
        or ""
    ).strip()


def require_admin(request: Request, user: User):
    """Confirmation is limited to the configured key or an ADMIN_EMAILS account."""
    expected = _admin_key()
    supplied = (request.headers.get("x-admin-key") or "").strip()
    if expected:
        if supplied and secrets.compare_digest(supplied, expected):
            return "admin-key"
    elif is_admin(user):
        return f"admin:{user.username}"
    raise HTTPException(
        status_code=403,
        detail="Administrator access required. Set BILLING_ADMIN_KEY or use the owner account.",
    )


async def _generate_reference(db: AsyncSession) -> str:
    for _ in range(20):
        token = "".join(secrets.choice(REFERENCE_ALPHABET) for _ in range(6))
        reference = f"MZN-{token}"
        found = await db.execute(select(PaymentRequest.id).where(PaymentRequest.reference == reference))
        if found.scalar_one_or_none() is None:
            return reference
    raise HTTPException(status_code=500, detail="Could not generate a payment reference. Please try again.")


async def _owned_payment(db: AsyncSession, payment_id: int, user: User) -> PaymentRequest:
    result = await db.execute(select(PaymentRequest).where(PaymentRequest.id == payment_id))
    payment = result.scalar_one_or_none()
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment request not found")
    if payment.user_id != user.id:
        raise HTTPException(status_code=403, detail="This payment request belongs to another account")
    return payment


class CreateRequestPayload(BaseModel):
    plan: str
    method: str


class SubmitPayload(BaseModel):
    transaction_reference: str
    note: Optional[str] = None


class RejectPayload(BaseModel):
    admin_note: Optional[str] = None


@router.get("/plans")
async def list_plans():
    return {
        "plans": list(PLANS.values()),
        "paid_plans": list(PAID_PLANS),
        "methods": list(METHODS),
        "paypal_email": getattr(settings, "BILLING_PAYPAL_EMAIL", "") or "",
        "cib_account": getattr(settings, "BILLING_CIB_ACCOUNT", "") or "",
        "edahabia_account": getattr(settings, "BILLING_EDAHABIA_ACCOUNT", "") or "",
        "support_email": getattr(settings, "BILLING_SUPPORT_EMAIL", "") or "",
        "trial_days": TRIAL_DAYS,
        "online_checkout": checkout_configured(),
        "checkout_mode": (getattr(settings, "CHARGILY_MODE", "test") or "test").lower(),
    }


@router.get("/me")
async def billing_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(PaymentRequest)
        .where(PaymentRequest.user_id == current_user.id)
        .order_by(PaymentRequest.id.desc())
        .limit(30)
    )
    payments = result.scalars().all()
    plan = current_user.plan or "free"
    effective = effective_plan(current_user)
    limits = PLANS.get(effective, PLANS["free"])
    return {
        "plan": plan,
        "effective_plan": effective,
        "trial_active": trial_active(current_user),
        "trial_days_left": trial_days_left(current_user),
        "trial_days": TRIAL_DAYS,
        "trial_ends_at": current_user.trial_ends_at.isoformat() if current_user.trial_ends_at else None,
        "limits": limits,
        "is_admin": is_admin(current_user),
        "admin_key_configured": bool(_admin_key()),
        "requests": [payment_public(payment) for payment in payments],
    }


@router.get("/admin/requests")
async def admin_requests(
    request: Request,
    status: str = "open",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(request, current_user)
    statement = select(PaymentRequest).order_by(PaymentRequest.id.desc()).limit(100)
    if status == "open":
        statement = statement.where(PaymentRequest.status.in_(OPEN_STATUSES))
    elif status in ("pending", "submitted", "confirmed", "rejected", "cancelled"):
        statement = statement.where(PaymentRequest.status == status)
    result = await db.execute(statement)
    payments = result.scalars().all()

    member_ids = {payment.user_id for payment in payments}
    members = {}
    if member_ids:
        member_rows = await db.execute(select(User).where(User.id.in_(member_ids)))
        for member in member_rows.scalars().all():
            members[member.id] = {
                "id": member.id,
                "username": member.username,
                "full_name": member.full_name or member.username,
                "email": member.email,
                "plan": member.plan,
            }

    items = []
    for payment in payments:
        data = payment_public(payment)
        data["member"] = members.get(payment.user_id)
        items.append(data)
    return {"requests": items}


@router.post("/requests")
async def create_request(
    payload: CreateRequestPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    plan = (payload.plan or "").strip().lower()
    method = (payload.method or "").strip().lower()
    if plan not in PAID_PLANS:
        raise HTTPException(status_code=400, detail="Choose Pro or Enterprise to create a payment request.")
    if method not in METHODS:
        raise HTTPException(status_code=400, detail="Unsupported payment method.")

    existing = await db.execute(
        select(PaymentRequest).where(
            PaymentRequest.user_id == current_user.id,
            PaymentRequest.plan == plan,
            PaymentRequest.status.in_(OPEN_STATUSES),
        )
    )
    if existing.scalars().first() is not None:
        raise HTTPException(
            status_code=409,
            detail="You already have a pending request for this plan.",
        )

    definition = PLANS[plan]
    payment = PaymentRequest(
        reference=await _generate_reference(db),
        user_id=current_user.id,
        plan=plan,
        method=method,
        amount=definition["price"],
        currency=definition["currency"],
        status="pending",
    )
    db.add(payment)
    await db.commit()
    await db.refresh(payment)
    return {"request": payment_public(payment)}


@router.post("/requests/{payment_id}/submit")
async def submit_payment(
    payment_id: int,
    payload: SubmitPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    payment = await _owned_payment(db, payment_id, current_user)
    if payment.status not in OPEN_STATUSES:
        raise HTTPException(status_code=400, detail="This payment request is no longer open.")
    reference = (payload.transaction_reference or "").strip()
    if len(reference) < 2:
        raise HTTPException(status_code=400, detail="Enter the transaction reference from your payment.")
    payment.transaction_reference = reference[:200]
    payment.note = (payload.note or "").strip()[:2000] or None
    payment.status = "submitted"
    payment.submitted_at = datetime.utcnow()
    await db.commit()
    await db.refresh(payment)
    return {"request": payment_public(payment)}


@router.post("/requests/{payment_id}/cancel")
async def cancel_request(
    payment_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    payment = await _owned_payment(db, payment_id, current_user)
    if payment.status not in OPEN_STATUSES:
        raise HTTPException(status_code=400, detail="Only pending or submitted requests can be cancelled.")
    payment.status = "cancelled"
    await db.commit()
    await db.refresh(payment)
    return {"request": payment_public(payment)}


@router.post("/requests/{payment_id}/confirm")
async def confirm_payment(
    payment_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    confirmed_by = require_admin(request, current_user)
    result = await db.execute(select(PaymentRequest).where(PaymentRequest.id == payment_id))
    payment = result.scalar_one_or_none()
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment request not found")
    if payment.status not in OPEN_STATUSES:
        raise HTTPException(status_code=400, detail="This payment request is already closed.")

    member_result = await db.execute(select(User).where(User.id == payment.user_id))
    member = member_result.scalar_one_or_none()
    if member is None:
        raise HTTPException(status_code=404, detail="The member no longer exists")

    member.plan = payment.plan
    payment.status = "confirmed"
    payment.confirmed_at = datetime.utcnow()
    payment.confirmed_by = confirmed_by[:100]
    await db.commit()
    await db.refresh(payment)
    return {"request": payment_public(payment), "plan": member.plan}


@router.post("/requests/{payment_id}/reject")
async def reject_payment(
    payment_id: int,
    payload: RejectPayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin(request, current_user)
    result = await db.execute(select(PaymentRequest).where(PaymentRequest.id == payment_id))
    payment = result.scalar_one_or_none()
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment request not found")
    if payment.status not in OPEN_STATUSES:
        raise HTTPException(status_code=400, detail="This payment request is already closed.")
    payment.status = "rejected"
    payment.admin_note = (payload.admin_note or "").strip()[:2000] or None
    await db.commit()
    await db.refresh(payment)
    return {"request": payment_public(payment)}


@router.post("/checkout")
async def online_checkout(
    payload: CreateRequestPayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Start an online checkout for a paid plan (Chargily).

    A manual payment request is created first, so the same record is confirmed
    by the webhook and remains visible in the billing history either way.
    """
    if not checkout_configured():
        raise HTTPException(
            status_code=503,
            detail="Online checkout is not configured. Use the manual CIB, Edahabia or PayPal flow.",
        )
    plan = (payload.plan or "").strip().lower()
    if plan not in PAID_PLANS:
        raise HTTPException(status_code=400, detail="Choose Pro or Enterprise to pay online")

    definition = PLANS[plan]
    payment = PaymentRequest(
        reference=await _generate_reference(db),
        user_id=current_user.id,
        plan=plan,
        method="chargily",
        amount=definition["price"],
        currency=definition["currency"],
        status="pending",
    )
    db.add(payment)
    await db.flush()

    base = (getattr(settings, "WEB_BASE_URL", "") or settings.PUBLIC_ORIGIN or str(request.base_url)).rstrip("/")
    try:
        checkout = await create_checkout(
            amount=int(definition["price"]),
            description=f"Ostade {plan} plan",
            success_url=f"{base}/billing/?paid=1",
            failure_url=f"{base}/billing/?failed=1",
            metadata={"kind": "plan", "payment_id": payment.id, "user_id": current_user.id, "plan": plan},
        )
    except RuntimeError as exc:
        await db.rollback()
        raise HTTPException(status_code=502, detail=str(exc))

    payment.transaction_reference = checkout.get("id")
    await log_audit(db, current_user, "billing.checkout", "payment", payment.id, {"plan": plan}, request)
    await db.commit()
    return {"checkout": checkout, "request": payment_public(payment)}


@router.post("/downgrade")
async def downgrade_to_free(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    current_user.plan = "free"
    # Leaving a paid plan also ends the trial window so the downgrade is real.
    current_user.trial_ends_at = None
    open_requests = await db.execute(
        select(PaymentRequest).where(
            PaymentRequest.user_id == current_user.id,
            PaymentRequest.status.in_(OPEN_STATUSES),
        )
    )
    for payment in open_requests.scalars().all():
        payment.status = "cancelled"
    await db.commit()
    await db.refresh(current_user)
    return {"plan": current_user.plan}
