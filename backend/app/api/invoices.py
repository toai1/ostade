"""Invoices: bill a client and get paid.

Manual bank/CIB/Edahabia settlement stays first-class. When Chargily is
configured, the same invoice also gets an online checkout link, and the webhook
in ``api.payments`` marks it paid automatically.
"""
from __future__ import annotations

import html
import os
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user, require_lawyer
from app.core.audit import log_audit
from app.core.config import settings
from app.core.database import get_db
from app.core.links import base_url
from app.core.payments import configured as checkout_configured, create_checkout
from app.core.practice import add_activity, firm_ids_for, get_matter, now
from app.core.notify import deliver, queue
from app.models.legal import Invoice, Matter
from app.models.user import User

router = APIRouter()

STATUSES = ("draft", "sent", "paid", "overdue", "void")


class InvoiceItem(BaseModel):
    description: str
    quantity: Optional[float] = 1
    unit_price: Optional[float] = 0


class InvoicePayload(BaseModel):
    matter_id: Optional[int] = None
    client_name: Optional[str] = None
    client_email: Optional[str] = None
    client_address: Optional[str] = None
    currency: Optional[str] = "DZD"
    items: list[InvoiceItem] = []
    tax_rate: Optional[float] = None
    notes: Optional[str] = None
    due_at: Optional[datetime] = None
    status: Optional[str] = "draft"


class PaymentPayload(BaseModel):
    method: Optional[str] = "manual"
    reference: Optional[str] = None
    paid_at: Optional[datetime] = None


def _invoice_public(row: Invoice) -> dict:
    return {
        "id": row.id,
        "number": row.number,
        "matter_id": row.matter_id,
        "client_name": row.client_name or "",
        "client_email": row.client_email or "",
        "client_address": row.client_address or "",
        "currency": row.currency or "DZD",
        "items": row.items or [],
        "subtotal": row.subtotal or 0,
        "tax_rate": row.tax_rate or 0,
        "total": row.total or 0,
        "status": row.status or "draft",
        "notes": row.notes or "",
        "issued_at": row.issued_at.isoformat() if row.issued_at else None,
        "due_at": row.due_at.isoformat() if row.due_at else None,
        "paid_at": row.paid_at.isoformat() if row.paid_at else None,
        "payment_method": row.payment_method,
        "payment_reference": row.payment_reference,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


def _normalise_items(items: list[InvoiceItem]) -> list[dict]:
    clean = []
    for item in items[:60]:
        description = (item.description or "").strip()[:300]
        if not description:
            continue
        quantity = max(0.0, float(item.quantity or 0))
        unit_price = max(0.0, float(item.unit_price or 0))
        clean.append({
            "description": description,
            "quantity": quantity,
            "unit_price": unit_price,
            "amount": round(quantity * unit_price, 2),
        })
    return clean


def _totals(items: list[dict], tax_rate: float) -> tuple[float, float, float]:
    subtotal = round(sum(item["amount"] for item in items), 2)
    tax = round(subtotal * (max(0.0, float(tax_rate or 0)) / 100.0), 2)
    return subtotal, tax, round(subtotal + tax, 2)


async def _unique_number(db: AsyncSession) -> str:
    year = datetime.utcnow().year
    for _ in range(20):
        candidate = f"INV-{year}-{secrets.randbelow(9000) + 1000}"
        found = await db.execute(select(Invoice.id).where(Invoice.number == candidate))
        if found.scalar_one_or_none() is None:
            return candidate
    return f"INV-{year}-{secrets.token_hex(4).upper()}"


async def _invoice_for_user(db: AsyncSession, invoice_id: int, user: User, write: bool = False) -> Invoice:
    row = (await db.execute(select(Invoice).where(Invoice.id == invoice_id))).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if row.user_id == user.id:
        return row
    if row.matter_id:
        matter = (await db.execute(select(Matter).where(Matter.id == row.matter_id))).scalar_one_or_none()
        if matter is not None:
            await get_matter(db, matter.id, user, write=write)
            return row
    raise HTTPException(status_code=403, detail="This invoice belongs to another practice")


def _refresh_overdue(row: Invoice) -> None:
    if row.status == "sent" and row.due_at and row.due_at < now():
        row.status = "overdue"


@router.get("")
async def list_invoices(
    status: Optional[str] = None,
    matter_id: Optional[int] = None,
    limit: int = Query(200, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    firm_ids = await firm_ids_for(db, current_user.id)
    clauses = [Invoice.user_id == current_user.id]
    if firm_ids:
        matter_ids = (await db.execute(select(Matter.id).where(Matter.firm_id.in_(firm_ids)))).scalars().all()
        if matter_ids:
            clauses.append(Invoice.matter_id.in_(matter_ids))
    from sqlalchemy import or_
    stmt = select(Invoice).where(or_(*clauses))
    if status in STATUSES:
        stmt = stmt.where(Invoice.status == status)
    if matter_id is not None:
        stmt = stmt.where(Invoice.matter_id == matter_id)
    rows = (await db.execute(stmt.order_by(Invoice.id.desc()).limit(limit))).scalars().all()
    changed = False
    for row in rows:
        before = row.status
        _refresh_overdue(row)
        changed = changed or row.status != before
    if changed:
        await db.commit()
    return {"invoices": [_invoice_public(row) for row in rows], "count": len(rows)}


@router.get("/summary")
async def invoice_summary(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await require_lawyer(current_user)
    rows = (await db.execute(
        select(Invoice.status, func.count(Invoice.id), func.coalesce(func.sum(Invoice.total), 0))
        .where(Invoice.user_id == current_user.id)
        .group_by(Invoice.status)
    )).all()
    by_status = {row[0]: {"count": row[1], "total": float(row[2])} for row in rows}
    return {
        "by_status": by_status,
        "outstanding": sum(v["total"] for k, v in by_status.items() if k in ("sent", "overdue")),
        "paid": by_status.get("paid", {}).get("total", 0),
        "currency": "DZD",
    }


@router.post("", status_code=201)
async def create_invoice(
    payload: InvoicePayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    matter = None
    if payload.matter_id is not None:
        matter = await get_matter(db, payload.matter_id, current_user, write=True)

    items = _normalise_items(payload.items)
    if not items:
        raise HTTPException(status_code=400, detail="Add at least one line item")
    tax_rate = settings.INVOICE_TAX_RATE if payload.tax_rate is None else payload.tax_rate
    subtotal, _tax, total = _totals(items, tax_rate)
    due = payload.due_at or (now() + timedelta(days=max(1, settings.INVOICE_DUE_DAYS)))

    row = Invoice(
        number=await _unique_number(db),
        user_id=current_user.id,
        matter_id=matter.id if matter else None,
        client_name=(payload.client_name or (matter.client_name if matter else "") or "").strip()[:200] or None,
        client_email=(payload.client_email or (matter.client_email if matter else "") or "").strip()[:255] or None,
        client_address=(payload.client_address or "").strip()[:300] or None,
        currency=(payload.currency or (matter.currency if matter else "DZD") or "DZD")[:10],
        items=items,
        subtotal=subtotal,
        tax_rate=float(tax_rate or 0),
        total=total,
        status=payload.status if payload.status in STATUSES else "draft",
        notes=(payload.notes or "").strip()[:4000] or None,
        due_at=due,
    )
    db.add(row)
    await db.flush()
    if matter:
        add_activity(db, matter, current_user, "invoice", f"Invoice created: {row.number} — {total:.2f} {row.currency}")
    await log_audit(db, current_user, "invoice.create", "invoice", row.id, {"total": total}, request)
    await db.commit()
    await db.refresh(row)
    return {"invoice": _invoice_public(row)}


@router.get("/{invoice_id}")
async def get_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = await _invoice_for_user(db, invoice_id, current_user)
    _refresh_overdue(row)
    await db.commit()
    return {"invoice": _invoice_public(row)}


@router.put("/{invoice_id}")
async def update_invoice(
    invoice_id: int,
    payload: InvoicePayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = await _invoice_for_user(db, invoice_id, current_user, write=True)
    if row.status == "paid":
        raise HTTPException(status_code=400, detail="A paid invoice cannot be edited")
    items = _normalise_items(payload.items)
    if not items:
        raise HTTPException(status_code=400, detail="Add at least one line item")
    tax_rate = row.tax_rate if payload.tax_rate is None else payload.tax_rate
    subtotal, _tax, total = _totals(items, tax_rate)
    row.matter_id = payload.matter_id if payload.matter_id is not None else row.matter_id
    row.client_name = (payload.client_name or "").strip()[:200] or row.client_name
    row.client_email = (payload.client_email or "").strip()[:255] or row.client_email
    row.client_address = (payload.client_address or "").strip()[:300] or row.client_address
    row.items = items
    row.subtotal = subtotal
    row.tax_rate = float(tax_rate or 0)
    row.total = total
    row.notes = (payload.notes or "").strip()[:4000] or None
    row.due_at = payload.due_at or row.due_at
    if payload.status in STATUSES and payload.status != "paid":
        row.status = payload.status
    await log_audit(db, current_user, "invoice.update", "invoice", row.id, {"total": total}, request)
    await db.commit()
    await db.refresh(row)
    return {"invoice": _invoice_public(row)}


@router.delete("/{invoice_id}", status_code=204)
async def void_invoice(
    invoice_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = await _invoice_for_user(db, invoice_id, current_user, write=True)
    if row.status == "paid":
        raise HTTPException(status_code=400, detail="A paid invoice cannot be voided")
    row.status = "void"
    await log_audit(db, current_user, "invoice.void", "invoice", row.id, {}, request)
    await db.commit()
    return None


@router.post("/{invoice_id}/send")
async def send_invoice(
    invoice_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = await _invoice_for_user(db, invoice_id, current_user, write=True)
    if not row.client_email:
        raise HTTPException(status_code=400, detail="Add the client's email before sending")
    base = base_url(request)
    portal_link = ""
    matter = None
    if row.matter_id:
        matter = (await db.execute(select(Matter).where(Matter.id == row.matter_id))).scalar_one_or_none()
        if matter and matter.portal_token and matter.portal_enabled:
            portal_link = f"{base}/portal/?t={matter.portal_token}"

    body = (
        f"Hello {row.client_name or ''},\n\n"
        f"Invoice {row.number} — {row.total:.2f} {row.currency}\n"
        f"Due: {row.due_at.date().isoformat() if row.due_at else 'on receipt'}\n\n"
        f"{row.notes or ''}\n\n"
        + (f"View it in your client portal:\n{portal_link}\n" if portal_link else "")
        + "\nThank you."
    )
    note = await queue(db, current_user.id, "email", row.client_email, f"Invoice {row.number}", body, "invoice", row.id)
    await db.flush()
    await deliver(note)
    row.status = "sent" if row.status in ("draft", "overdue") else row.status
    if matter:
        add_activity(db, matter, current_user, "invoice", f"Invoice sent: {row.number}")
    await log_audit(db, current_user, "invoice.send", "invoice", row.id, {"email": row.client_email}, request)
    await db.commit()
    await db.refresh(row)
    return {"invoice": _invoice_public(row), "delivery": note.status, "portal_link": portal_link or None}


@router.post("/{invoice_id}/mark-paid")
async def mark_paid(
    invoice_id: int,
    payload: PaymentPayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = await _invoice_for_user(db, invoice_id, current_user, write=True)
    row.status = "paid"
    row.paid_at = payload.paid_at or now()
    row.payment_method = (payload.method or "manual")[:30]
    row.payment_reference = (payload.reference or "").strip()[:120] or None
    if row.matter_id:
        matter = (await db.execute(select(Matter).where(Matter.id == row.matter_id))).scalar_one_or_none()
        if matter:
            add_activity(db, matter, current_user, "payment", f"Invoice paid: {row.number} — {row.total:.2f} {row.currency}")
    await log_audit(db, current_user, "invoice.paid", "invoice", row.id, {"method": row.payment_method}, request)
    await db.commit()
    await db.refresh(row)
    return {"invoice": _invoice_public(row)}


async def _checkout_for_invoice(row: Invoice, base: str, portal_token: Optional[str] = None) -> dict:
    if not checkout_configured():
        return {
            "configured": False,
            "message": "Online checkout is not configured. Use a bank transfer, CIB or Edahabia and record the reference.",
            "manual": {
                "cib_account": getattr(settings, "BILLING_CIB_ACCOUNT", "") or "",
                "edahabia_account": getattr(settings, "BILLING_EDAHABIA_ACCOUNT", "") or "",
                "support_email": getattr(settings, "BILLING_SUPPORT_EMAIL", "") or "",
            },
        }
    success = f"{base}/portal/?t={portal_token}&paid=1" if portal_token else f"{base}/billing/?paid=1"
    checkout = await create_checkout(
        amount=int(round(row.total or 0)),
        description=f"Invoice {row.number}",
        success_url=success,
        metadata={"kind": "invoice", "invoice_id": row.id, "user_id": row.user_id},
    )
    row.payment_reference = checkout.get("id")
    return {"configured": True, **checkout}


@router.post("/{invoice_id}/checkout")
async def invoice_checkout(
    invoice_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = await _invoice_for_user(db, invoice_id, current_user, write=True)
    if row.status == "paid":
        raise HTTPException(status_code=400, detail="This invoice is already paid")
    result = await _checkout_for_invoice(row, base_url(request))
    await db.commit()
    return result


# ---------------------------------------------------------------------------
# Public invoice views through the matter portal token
# ---------------------------------------------------------------------------


async def _portal_invoice(db: AsyncSession, token: str, invoice_id: int) -> tuple[Matter, Invoice]:
    matter = (await db.execute(
        select(Matter).where(Matter.portal_token == token, Matter.portal_enabled.is_(True))
    )).scalar_one_or_none()
    if matter is None:
        raise HTTPException(status_code=404, detail="This client link is not active")
    row = (await db.execute(
        select(Invoice).where(Invoice.id == invoice_id, Invoice.matter_id == matter.id)
    )).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return matter, row


def _invoice_html(row: Invoice) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(item.get('description', ''))}</td>"
        f"<td class='num'>{item.get('quantity', 0):g}</td>"
        f"<td class='num'>{item.get('unit_price', 0):,.2f}</td>"
        f"<td class='num'>{item.get('amount', 0):,.2f}</td></tr>"
        for item in (row.items or [])
    )
    tax = (row.subtotal or 0) * ((row.tax_rate or 0) / 100.0)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Invoice {html.escape(row.number)}</title>
<style>
  body {{ font-family: Georgia, 'Times New Roman', serif; color: #0f172a; margin: 0; padding: 48px; }}
  h1 {{ font-size: 28px; margin: 0 0 4px; }}
  .brand {{ color: #2f466b; letter-spacing: .18em; text-transform: uppercase; font-size: 11px; }}
  .meta, .totals {{ width: 100%; border-collapse: collapse; margin-top: 28px; }}
  .meta td {{ padding: 4px 0; vertical-align: top; }}
  .items {{ width: 100%; border-collapse: collapse; margin-top: 28px; }}
  .items th {{ text-align: left; font-size: 11px; text-transform: uppercase; letter-spacing: .08em;
               border-bottom: 2px solid #2f466b; padding: 8px 6px; }}
  .items td {{ border-bottom: 1px solid #e2e8f0; padding: 10px 6px; }}
  .num {{ text-align: right; }}
  .totals td {{ padding: 6px; }}
  .total {{ font-size: 20px; font-weight: bold; border-top: 2px solid #2f466b; }}
  .muted {{ color: #64748b; }}
  @media print {{ body {{ padding: 24px; }} }}
</style></head>
<body>
  <div class="brand">Ostade · for lawyers</div>
  <h1>Invoice {html.escape(row.number)}</h1>
  <div class="muted">Issued {row.issued_at.date().isoformat() if row.issued_at else ''} ·
    Due {row.due_at.date().isoformat() if row.due_at else 'on receipt'} ·
    Status {html.escape(row.status or '')}</div>
  <table class="meta"><tr>
    <td><strong>Billed to</strong><br>{html.escape(row.client_name or '')}<br>
      {html.escape(row.client_address or '')}<br>{html.escape(row.client_email or '')}</td>
    <td class="num"><strong>Amount due</strong><br>
      <span class="total">{row.total:,.2f} {html.escape(row.currency or 'DZD')}</span></td>
  </tr></table>
  <table class="items"><thead><tr>
    <th>Description</th><th class="num">Qty</th><th class="num">Unit</th><th class="num">Amount</th>
  </tr></thead><tbody>{rows}</tbody></table>
  <table class="totals">
    <tr><td class="muted">Subtotal</td><td class="num">{row.subtotal:,.2f} {html.escape(row.currency or 'DZD')}</td></tr>
    <tr><td class="muted">Tax ({row.tax_rate or 0:g}%)</td><td class="num">{tax:,.2f} {html.escape(row.currency or 'DZD')}</td></tr>
    <tr><td><strong>Total</strong></td><td class="num total">{row.total:,.2f} {html.escape(row.currency or 'DZD')}</td></tr>
  </table>
  <p class="muted" style="margin-top:36px">{html.escape(row.notes or '')}</p>
  <p class="muted" style="margin-top:44px;font-size:12px">Generated by Ostade. Keep this document for your records.</p>
</body></html>"""


@router.get("/public/{token}/{invoice_id}")
async def public_invoice(token: str, invoice_id: int, db: AsyncSession = Depends(get_db)):
    _matter, row = await _portal_invoice(db, token, invoice_id)
    return {
        "invoice": _invoice_public(row),
        "checkout_configured": checkout_configured(),
    }


@router.get("/public/{token}/{invoice_id}/print", response_class=HTMLResponse)
async def public_invoice_print(token: str, invoice_id: int, db: AsyncSession = Depends(get_db)):
    _matter, row = await _portal_invoice(db, token, invoice_id)
    return HTMLResponse(_invoice_html(row))


@router.post("/public/{token}/{invoice_id}/checkout")
async def public_invoice_checkout(token: str, invoice_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    matter, row = await _portal_invoice(db, token, invoice_id)
    if row.status == "paid":
        raise HTTPException(status_code=400, detail="This invoice is already paid")
    result = await _checkout_for_invoice(row, base_url(request), portal_token=matter.portal_token)
    await db.commit()
    return result


@router.get("/{invoice_id}/print", response_class=HTMLResponse)
async def invoice_print(
    invoice_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = await _invoice_for_user(db, invoice_id, current_user)
    return HTMLResponse(_invoice_html(row))
