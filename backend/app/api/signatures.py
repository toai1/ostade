"""Simple electronic signatures with a tamper-evident certificate.

A request stores the SHA-256 of the exact content being signed. On signing the
content is hashed again; a mismatch is refused. The certificate records the
signer's name, time, IP and user agent, which is the practical standard for
engagement letters, retainers and settlements. It is explicitly labelled as a
simple (not qualified) signature.
"""
from __future__ import annotations

import hashlib
import html
import os
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user
from app.core.audit import log_audit, request_ip
from app.core.config import settings
from app.core.database import get_db
from app.core.links import base_url
from app.core.notify import deliver, queue
from app.core.practice import add_activity, get_matter, new_token, now
from app.models.legal import Invoice, Matter, MatterDocument, SignatureRequest
from app.models.user import User

router = APIRouter()


class SignaturePayload(BaseModel):
    title: str
    body: Optional[str] = None
    signer_name: str
    signer_email: Optional[str] = None
    matter_id: Optional[int] = None
    document_id: Optional[int] = None
    invoice_id: Optional[int] = None
    expires_in_days: Optional[int] = None


class SignPayload(BaseModel):
    signer_name: str
    signature_data: str
    consent: bool = False


class DeclinePayload(BaseModel):
    reason: Optional[str] = None


def _public(row: SignatureRequest, include_body: bool = True) -> dict:
    return {
        "id": row.id,
        "token": row.token,
        "title": row.title,
        "body": (row.body or "") if include_body else "",
        "signer_name": row.signer_name,
        "signer_email": row.signer_email or "",
        "status": row.status,
        "content_hash": row.content_hash,
        "matter_id": row.matter_id,
        "document_id": row.document_id,
        "invoice_id": row.invoice_id,
        "signed_name": row.signed_name,
        "signed_at": row.signed_at.isoformat() if row.signed_at else None,
        "expires_at": row.expires_at.isoformat() if row.expires_at else None,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "is_signed": row.status == "signed",
    }


def _content_hash(*, title: str, body: str, signer: str, file_bytes: Optional[bytes] = None) -> str:
    digest = hashlib.sha256()
    digest.update((title or "").encode("utf-8"))
    digest.update(b"\x1f")
    digest.update((body or "").encode("utf-8"))
    digest.update(b"\x1f")
    digest.update((signer or "").encode("utf-8"))
    if file_bytes:
        digest.update(b"\x1f")
        digest.update(file_bytes)
    return digest.hexdigest()


async def _stored_file_hash(path: Optional[str]) -> Optional[bytes]:
    if not path or not os.path.isfile(path):
        return None
    with open(path, "rb") as handle:
        return handle.read()


@router.get("")
async def list_signatures(
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(SignatureRequest).where(SignatureRequest.user_id == current_user.id)
    if status in ("pending", "signed", "declined", "cancelled", "expired"):
        stmt = stmt.where(SignatureRequest.status == status)
    rows = (await db.execute(stmt.order_by(SignatureRequest.id.desc()).limit(200))).scalars().all()
    return {"signatures": [_public(row, include_body=False) for row in rows], "count": len(rows)}


@router.post("", status_code=201)
async def create_signature(
    payload: SignaturePayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    title = (payload.title or "").strip()[:240]
    signer = (payload.signer_name or "").strip()[:200]
    if len(title) < 2:
        raise HTTPException(status_code=400, detail="Give the document a title")
    if len(signer) < 2:
        raise HTTPException(status_code=400, detail="Enter the signer's name")

    matter = None
    document = None
    invoice = None
    if payload.matter_id is not None:
        matter = await get_matter(db, payload.matter_id, current_user, write=True)
    if payload.document_id is not None:
        document = (await db.execute(select(MatterDocument).where(MatterDocument.id == payload.document_id))).scalar_one_or_none()
        if document is None:
            raise HTTPException(status_code=404, detail="Document not found")
        if matter is None:
            matter = await get_matter(db, document.matter_id, current_user, write=True)
        elif document.matter_id != matter.id:
            raise HTTPException(status_code=400, detail="Document does not belong to this matter")
    if payload.invoice_id is not None:
        invoice = (await db.execute(select(Invoice).where(Invoice.id == payload.invoice_id))).scalar_one_or_none()
        if invoice is None or invoice.user_id != current_user.id:
            raise HTTPException(status_code=404, detail="Invoice not found")

    file_bytes = await _stored_file_hash(document.stored_path) if document else None
    digest = _content_hash(title=title, body=payload.body or "", signer=signer, file_bytes=file_bytes)
    days = max(1, min(int(payload.expires_in_days or settings.SIGNATURE_LINK_TTL_DAYS), 365))

    row = SignatureRequest(
        token=new_token(),
        user_id=current_user.id,
        matter_id=matter.id if matter else None,
        document_id=document.id if document else None,
        invoice_id=invoice.id if invoice else None,
        title=title,
        body=(payload.body or "").strip()[:20000] or None,
        signer_name=signer,
        signer_email=(payload.signer_email or "").strip()[:255] or None,
        status="pending",
        content_hash=digest,
        expires_at=now() + timedelta(days=days),
    )
    db.add(row)
    await db.flush()
    if matter:
        add_activity(db, matter, current_user, "signature", f"Signature requested: {title} ({signer})")
    await log_audit(db, current_user, "signature.request", "signature", row.id, {"signer": signer}, request)
    await db.commit()
    await db.refresh(row)

    link = f"{base_url(request)}/sign/?t={row.token}"
    if row.signer_email:
        note = await queue(
            db, current_user.id, "email", row.signer_email,
            f"Signature requested: {title}",
            (
                f"Hello {signer},\n\n"
                f"{current_user.full_name or current_user.username} has asked you to sign:\n{title}\n\n"
                f"Review and sign here:\n{link}\n\n"
                f"This link expires on {row.expires_at.date().isoformat()}.\n"
            ),
            "signature", row.id,
        )
        await db.flush()
        await deliver(note)
        await db.commit()

    return {
        "signature": _public(row),
        "link": link,
        "disclaimer": "Simple electronic signature with an audit trail, not a qualified signature.",
    }


@router.get("/{signature_id}")
async def get_signature(
    signature_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = (await db.execute(
        select(SignatureRequest).where(SignatureRequest.id == signature_id, SignatureRequest.user_id == current_user.id)
    )).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Signature request not found")
    return {"signature": _public(row), "link": f"{base_url(request)}/sign/?t={row.token}"}


@router.post("/{signature_id}/cancel")
async def cancel_signature(
    signature_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = (await db.execute(
        select(SignatureRequest).where(SignatureRequest.id == signature_id, SignatureRequest.user_id == current_user.id)
    )).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Signature request not found")
    if row.status != "pending":
        raise HTTPException(status_code=400, detail="Only pending requests can be cancelled")
    row.status = "cancelled"
    await log_audit(db, current_user, "signature.cancel", "signature", row.id, {}, request)
    await db.commit()
    return {"signature": _public(row)}


# ---------------------------------------------------------------------------
# Public signing flow
# ---------------------------------------------------------------------------


async def _by_token(db: AsyncSession, token: str) -> SignatureRequest:
    row = (await db.execute(select(SignatureRequest).where(SignatureRequest.token == token))).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="This signature link is not valid")
    if row.status == "pending" and row.expires_at and row.expires_at < now():
        row.status = "expired"
        await db.commit()
    return row


@router.get("/public/{token}")
async def public_signature(token: str, db: AsyncSession = Depends(get_db)):
    row = await _by_token(db, token)
    matter = None
    if row.matter_id:
        matter = (await db.execute(select(Matter).where(Matter.id == row.matter_id))).scalar_one_or_none()
    document = None
    if row.document_id:
        document = (await db.execute(select(MatterDocument).where(MatterDocument.id == row.document_id))).scalar_one_or_none()
    owner = (await db.execute(select(User).where(User.id == row.user_id))).scalar_one_or_none()
    return {
        "signature": _public(row),
        "document": {
            "id": document.id,
            "filename": document.filename,
            "size": document.size,
        } if document else None,
        "matter": {
            "title": matter.title,
            "reference": matter.reference,
        } if matter else None,
        "requested_by": {
            "full_name": (owner.full_name or owner.username) if owner else "",
            "firm_name": (owner.firm_name or "") if owner else "",
        } if owner else None,
    }


@router.get("/public/{token}/document")
async def public_signature_document(token: str, db: AsyncSession = Depends(get_db)):
    row = await _by_token(db, token)
    if not row.document_id:
        raise HTTPException(status_code=404, detail="No document attached")
    document = (await db.execute(select(MatterDocument).where(MatterDocument.id == row.document_id))).scalar_one_or_none()
    if document is None or not os.path.isfile(document.stored_path):
        raise HTTPException(status_code=404, detail="Document not found")
    return FileResponse(document.stored_path, media_type=document.mime or "application/octet-stream", filename=document.filename)


@router.post("/public/{token}/sign")
async def sign_public(token: str, payload: SignPayload, request: Request, db: AsyncSession = Depends(get_db)):
    row = await _by_token(db, token)
    if row.status != "pending":
        raise HTTPException(status_code=409, detail="This request is no longer open for signature")
    if row.expires_at and row.expires_at < now():
        raise HTTPException(status_code=410, detail="This signature link has expired")
    if not payload.consent:
        raise HTTPException(status_code=400, detail="Please confirm that you agree to sign electronically")
    signed_name = (payload.signer_name or "").strip()[:200]
    if len(signed_name) < 2:
        raise HTTPException(status_code=400, detail="Type your full name")
    signature = (payload.signature_data or "").strip()
    if not signature.startswith("data:image/"):
        raise HTTPException(status_code=400, detail="Draw your signature before submitting")
    if len(signature) > 4_000_000:
        raise HTTPException(status_code=413, detail="Signature image is too large")

    document = None
    if row.document_id:
        document = (await db.execute(select(MatterDocument).where(MatterDocument.id == row.document_id))).scalar_one_or_none()
    file_bytes = await _stored_file_hash(document.stored_path) if document else None
    digest = _content_hash(
        title=row.title,
        body=row.body or "",
        signer=row.signer_name,
        file_bytes=file_bytes,
    )
    if digest != row.content_hash:
        raise HTTPException(
            status_code=409,
            detail="The signed content changed after the request was created. Ask for a new link.",
        )

    row.status = "signed"
    row.signed_name = signed_name
    row.signed_at = now()
    row.signer_ip = request_ip(request)
    row.signer_agent = (request.headers.get("user-agent") or "")[:400]
    row.signature_data = signature

    matter = None
    if row.matter_id:
        matter = (await db.execute(select(Matter).where(Matter.id == row.matter_id))).scalar_one_or_none()
        if matter:
            add_activity(db, matter, None, "signature", f"Signed: {row.title} by {signed_name}")
    await log_audit(db, None, "signature.signed", "signature", row.id, {"signer": signed_name}, request)
    await db.commit()

    owner = (await db.execute(select(User).where(User.id == row.user_id))).scalar_one_or_none()
    if owner and owner.email:
        certificate = f"{base_url(request)}/api/signatures/public/{row.token}/certificate"
        note = await queue(
            db, owner.id, "email", owner.email,
            f"Signed: {row.title}",
            f"{signed_name} signed '{row.title}' on {row.signed_at.isoformat()} UTC.\nCertificate: {certificate}\n",
            "signature", row.id,
        )
        await db.flush()
        await deliver(note)
        await db.commit()

    return {
        "signature": _public(row),
        "certificate_url": f"/api/signatures/public/{row.token}/certificate",
    }


@router.post("/public/{token}/decline")
async def decline_public(token: str, payload: DeclinePayload, request: Request, db: AsyncSession = Depends(get_db)):
    row = await _by_token(db, token)
    if row.status != "pending":
        raise HTTPException(status_code=409, detail="This request is no longer open")
    row.status = "declined"
    await log_audit(db, None, "signature.declined", "signature", row.id, {"reason": payload.reason}, request)
    await db.commit()
    return {"signature": _public(row)}


@router.get("/public/{token}/certificate", response_class=HTMLResponse)
async def signature_certificate(token: str, db: AsyncSession = Depends(get_db)):
    row = await _by_token(db, token)
    if row.status != "signed":
        raise HTTPException(status_code=404, detail="This document has not been signed")
    signature_markup = ""
    if row.signature_data and row.signature_data.startswith("data:image/"):
        signature_markup = f'<img src="{html.escape(row.signature_data[:4_000_000])}" alt="Signature" style="max-height:110px">'
    return HTMLResponse(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Certificate — {html.escape(row.title)}</title>
<style>
 body {{ font-family: Georgia, serif; color:#0f172a; padding:48px; max-width:820px; margin:auto; }}
 h1 {{ font-size:24px; }} .brand {{ letter-spacing:.18em; text-transform:uppercase; font-size:11px; color:#2f466b; }}
 table {{ width:100%; border-collapse:collapse; margin-top:24px; }}
 td {{ padding:8px; border-bottom:1px solid #e2e8f0; vertical-align:top; }}
 .hash {{ font-family: ui-monospace, monospace; font-size:12px; word-break:break-all; }}
 .muted {{ color:#64748b; font-size:13px; }}
</style></head><body>
<div class="brand">Ostade · for lawyers</div>
<h1>Certificate of electronic signature</h1>
<p class="muted">This certifies that the document below was signed electronically. It is a simple
electronic signature with an audit trail, not a qualified electronic signature.</p>
<table>
<tr><td><strong>Document</strong></td><td>{html.escape(row.title)}</td></tr>
<tr><td><strong>Signer</strong></td><td>{html.escape(row.signed_name or row.signer_name)}</td></tr>
<tr><td><strong>Signed at (UTC)</strong></td><td>{row.signed_at.isoformat() if row.signed_at else ''}</td></tr>
<tr><td><strong>IP address</strong></td><td>{html.escape(row.signer_ip or '')}</td></tr>
<tr><td><strong>User agent</strong></td><td class="muted">{html.escape(row.signer_agent or '')}</td></tr>
<tr><td><strong>Content SHA-256</strong></td><td class="hash">{html.escape(row.content_hash or '')}</td></tr>
<tr><td><strong>Status</strong></td><td>{html.escape(row.status)}</td></tr>
</table>
<div style="margin-top:28px">{signature_markup}</div>
<p class="muted" style="margin-top:36px">Any change to the signed content produces a different
SHA-256 digest, which invalidates this certificate.</p>
</body></html>""")
