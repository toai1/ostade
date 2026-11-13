"""Client intake, portal and verified reviews.

The client side is what turns a lawyer-only network into a two-sided platform:
a prospective client submits an intake from a public link, the lawyer accepts
it into a matter, and the client follows the file through a private portal
token. A review is marked verified only when it comes through that portal.
"""
from __future__ import annotations

import time
from collections import deque
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user, require_lawyer
from app.api.schedule import CATEGORY_MAP
from app.core.audit import log_audit
from app.core.config import settings
from app.core.database import get_db
from app.core.links import base_url
from app.core.notify import deliver, queue
from app.core.practice import (
    add_activity,
    firm_role,
    firm_ids_for,
    matter_public,
    new_reference,
    new_token,
    now,
)
from app.models.legal import (
    ClientIntake,
    Invoice,
    LawyerReview,
    Matter,
    MatterActivity,
    MatterDocument,
    SignatureRequest,
)
from app.models.schedule import CaseEvent
from app.models.user import User

router = APIRouter()

INTAKE_STATUSES = ("new", "reviewing", "accepted", "declined", "converted")
URGENCIES = ("low", "normal", "high", "urgent")

# Very small in-process abuse guard for the public form (5 per IP per hour).
_INTAKE_HITS: dict[str, deque] = {}
INTAKE_LIMIT = 5
INTAKE_WINDOW = 3600


def _rate_ok(ip: str) -> bool:
    now_ts = time.monotonic()
    hits = _INTAKE_HITS.setdefault(ip, deque())
    while hits and now_ts - hits[0] > INTAKE_WINDOW:
        hits.popleft()
    if len(hits) >= INTAKE_LIMIT:
        return False
    hits.append(now_ts)
    return True


def _ip(request: Request) -> str:
    forwarded = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
    return forwarded or (request.client.host if request.client else "unknown")


class IntakePayload(BaseModel):
    lawyer_username: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    category: Optional[str] = "other"
    subject: str
    description: Optional[str] = None
    urgency: Optional[str] = "normal"
    preferred_contact: Optional[str] = "email"


class IntakeNotePayload(BaseModel):
    lawyer_note: Optional[str] = None


class ReviewPayload(BaseModel):
    rating: int
    body: Optional[str] = None


def _intake_public(row: ClientIntake) -> dict:
    return {
        "id": row.id,
        "token": row.token,
        "lawyer_id": row.lawyer_id,
        "name": row.name,
        "email": row.email or "",
        "phone": row.phone or "",
        "company": row.company or "",
        "category": row.category or "other",
        "subject": row.subject,
        "description": row.description or "",
        "urgency": row.urgency or "normal",
        "preferred_contact": row.preferred_contact or "email",
        "status": row.status or "new",
        "matter_id": row.matter_id,
        "lawyer_note": row.lawyer_note or "",
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


async def _intake_for_lawyer(db: AsyncSession, intake_id: int, user: User) -> ClientIntake:
    row = (await db.execute(select(ClientIntake).where(ClientIntake.id == intake_id))).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Request not found")
    allowed = row.lawyer_id == user.id
    if not allowed and row.firm_id:
        allowed = (await firm_role(db, user.id, row.firm_id)) is not None
    if not allowed:
        raise HTTPException(status_code=403, detail="This request belongs to another practice")
    return row


@router.post("/intake", status_code=201)
async def submit_intake(payload: IntakePayload, request: Request, db: AsyncSession = Depends(get_db)):
    """Public endpoint: anyone with a lawyer's intake link can submit a request."""
    if not _rate_ok(_ip(request)):
        raise HTTPException(status_code=429, detail="Too many requests from this address. Please try again later.")
    username = (payload.lawyer_username or "").strip().lower().lstrip("@")
    lawyer = (await db.execute(
        select(User).where(User.username == username, User.role == "lawyer", User.is_active.is_(True))
    )).scalar_one_or_none()
    if lawyer is None:
        raise HTTPException(status_code=404, detail="This intake link is not active")

    name = (payload.name or "").strip()
    subject = (payload.subject or "").strip()
    if len(name) < 2:
        raise HTTPException(status_code=400, detail="Please enter your name")
    if len(subject) < 4:
        raise HTTPException(status_code=400, detail="Please describe the subject in a few words")
    if not (payload.email or "").strip() and not (payload.phone or "").strip():
        raise HTTPException(status_code=400, detail="Add an email address or a phone number so the lawyer can reply")

    intake = ClientIntake(
        token=new_token(),
        lawyer_id=lawyer.id,
        name=name[:200],
        email=(payload.email or "").strip()[:255] or None,
        phone=(payload.phone or "").strip()[:60] or None,
        company=(payload.company or "").strip()[:200] or None,
        category=payload.category if payload.category in CATEGORY_MAP else "other",
        subject=subject[:240],
        description=(payload.description or "").strip()[:8000] or None,
        urgency=payload.urgency if payload.urgency in URGENCIES else "normal",
        preferred_contact=(payload.preferred_contact or "email")[:20],
        status="new",
    )
    db.add(intake)
    await log_audit(db, None, "intake.submit", "intake", None, {"lawyer": username}, request)
    await db.commit()
    await db.refresh(intake)

    base = base_url(request)
    body = (
        f"New client request on Ostade\n\n"
        f"From: {name}\n"
        f"Email: {intake.email or '-'}\nPhone: {intake.phone or '-'}\n"
        f"Subject: {intake.subject}\nUrgency: {intake.urgency}\n\n"
        f"{intake.description or ''}\n\n"
        f"Open the request: {base}/clients/?intake={intake.id}"
    )
    note = await queue(db, lawyer.id, "email", lawyer.email, "New client request on Ostade", body, "intake", intake.id)
    await db.flush()
    await deliver(note)
    phone = getattr(lawyer, "phone", None)
    if phone:
        whatsapp = await queue(
            db, lawyer.id, "whatsapp", phone,
            "New client request", f"{name}: {intake.subject}", "intake", intake.id,
        )
        await db.flush()
        await deliver(whatsapp)
    await db.commit()

    return {
        "request": _intake_public(intake),
        "message": "Your request has been sent. The lawyer will contact you using the details you provided.",
        "status_link": f"{base}/intake/?t={intake.token}",
    }


@router.get("/intake/{token}")
async def intake_status(token: str, db: AsyncSession = Depends(get_db)):
    row = (await db.execute(select(ClientIntake).where(ClientIntake.token == token))).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Request not found")
    lawyer = (await db.execute(select(User).where(User.id == row.lawyer_id))).scalar_one_or_none()
    return {
        "request": _intake_public(row),
        "lawyer": {
            "username": lawyer.username if lawyer else "",
            "full_name": (lawyer.full_name or lawyer.username) if lawyer else "",
            "firm_name": lawyer.firm_name if lawyer else "",
        },
    }


@router.get("/intakes")
async def list_intakes(
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    firm_ids = await firm_ids_for(db, current_user.id)
    clauses = [ClientIntake.lawyer_id == current_user.id]
    if firm_ids:
        clauses.append(ClientIntake.firm_id.in_(firm_ids))
    stmt = select(ClientIntake).where(clauses[0] if len(clauses) == 1 else or_(*clauses))
    if status in INTAKE_STATUSES:
        stmt = stmt.where(ClientIntake.status == status)
    rows = (await db.execute(stmt.order_by(ClientIntake.id.desc()).limit(200))).scalars().all()
    return {"intakes": [_intake_public(row) for row in rows], "count": len(rows)}


@router.get("/intakes/{intake_id}")
async def get_intake(
    intake_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = await _intake_for_lawyer(db, intake_id, current_user)
    return {"intake": _intake_public(row)}


@router.post("/intakes/{intake_id}/accept", status_code=201)
async def accept_intake(
    intake_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    intake = await _intake_for_lawyer(db, intake_id, current_user)
    if intake.status in ("accepted", "converted"):
        raise HTTPException(status_code=409, detail="This request has already been accepted")

    matter = Matter(
        owner_id=current_user.id,
        firm_id=intake.firm_id,
        client_user_id=None,
        title=intake.subject[:240],
        reference=new_reference(),
        category=intake.category or "other",
        status="active",
        priority="high" if intake.urgency in ("high", "urgent") else "normal",
        client_name=intake.name,
        client_email=intake.email,
        client_phone=intake.phone,
        client_company=intake.company,
        description=intake.description,
        portal_token=new_token(),
        portal_enabled=True,
    )
    db.add(matter)
    await db.flush()
    intake.status = "converted"
    intake.matter_id = matter.id
    add_activity(
        db, matter, current_user, "created",
        "Matter opened from a client request",
        f"Request from {intake.name}" + (f" — {intake.company}" if intake.company else ""),
    )
    await log_audit(db, current_user, "intake.accept", "matter", matter.id, {"intake": intake.id}, request)
    await db.commit()
    await db.refresh(matter)
    await db.refresh(intake)

    base = base_url(request)
    portal_link = f"{base}/portal/?t={matter.portal_token}"
    if intake.email:
        note = await queue(
            db, current_user.id, "email", intake.email,
            f"Your file has been opened — {matter.reference}",
            (
                f"Hello {intake.name},\n\n"
                f"Your file has been opened by {current_user.full_name or current_user.username}.\n"
                f"Reference: {matter.reference}\n\n"
                f"You can follow the status and documents here:\n{portal_link}\n"
            ),
            "matter", matter.id,
        )
        await db.flush()
        await deliver(note)
        await db.commit()

    return {"matter": matter_public(matter), "portal_link": portal_link, "intake": _intake_public(intake)}


@router.post("/intakes/{intake_id}/decline")
async def decline_intake(
    intake_id: int,
    payload: IntakeNotePayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    intake = await _intake_for_lawyer(db, intake_id, current_user)
    intake.status = "declined"
    intake.lawyer_note = (payload.lawyer_note or "").strip()[:2000] or None
    await log_audit(db, current_user, "intake.decline", "intake", intake.id, {}, request)
    await db.commit()
    await db.refresh(intake)
    return {"intake": _intake_public(intake)}


@router.post("/intakes/{intake_id}/note")
async def note_intake(
    intake_id: int,
    payload: IntakeNotePayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    intake = await _intake_for_lawyer(db, intake_id, current_user)
    intake.lawyer_note = (payload.lawyer_note or "").strip()[:2000] or None
    if intake.status == "new":
        intake.status = "reviewing"
    await db.commit()
    await db.refresh(intake)
    return {"intake": _intake_public(intake)}


# ---------------------------------------------------------------------------
# Public client portal
# ---------------------------------------------------------------------------


async def _portal_matter(db: AsyncSession, token: str) -> Matter:
    matter = (await db.execute(
        select(Matter).where(Matter.portal_token == token, Matter.portal_enabled.is_(True))
    )).scalar_one_or_none()
    if matter is None:
        raise HTTPException(status_code=404, detail="This client link is not active")
    return matter


@router.get("/portal/{token}")
async def client_portal(token: str, db: AsyncSession = Depends(get_db)):
    matter = await _portal_matter(db, token)
    lawyer = (await db.execute(select(User).where(User.id == matter.owner_id))).scalar_one_or_none()
    events = (await db.execute(
        select(CaseEvent)
        .where(CaseEvent.matter_id == matter.id, CaseEvent.status == "scheduled")
        .order_by(CaseEvent.starts_at.asc())
        .limit(10)
    )).scalars().all()
    documents = (await db.execute(
        select(MatterDocument)
        .where(MatterDocument.matter_id == matter.id, MatterDocument.visible_to_client.is_(True))
        .order_by(MatterDocument.id.desc())
    )).scalars().all()
    invoices = (await db.execute(
        select(Invoice).where(Invoice.matter_id == matter.id).order_by(Invoice.id.desc())
    )).scalars().all()
    signatures = (await db.execute(
        select(SignatureRequest)
        .where(SignatureRequest.matter_id == matter.id, SignatureRequest.status == "pending")
        .order_by(SignatureRequest.id.desc())
    )).scalars().all()
    timeline = (await db.execute(
        select(MatterActivity)
        .where(MatterActivity.matter_id == matter.id, MatterActivity.kind.in_(("status", "event", "deadline", "document", "portal")))
        .order_by(MatterActivity.id.desc())
        .limit(20)
    )).scalars().all()

    return {
        "matter": {
            "title": matter.title,
            "reference": matter.reference,
            "status": matter.status,
            "category": matter.category,
            "court": matter.court,
            "case_number": matter.case_number,
            "client_name": matter.client_name,
            "description": matter.description,
            "opened_at": matter.opened_at.isoformat() if matter.opened_at else None,
            "updated_at": matter.updated_at.isoformat() if matter.updated_at else None,
        },
        "lawyer": {
            "full_name": (lawyer.full_name or lawyer.username) if lawyer else "",
            "firm_name": (lawyer.firm_name or "") if lawyer else "",
            "email": (lawyer.email or "") if lawyer else "",
            "phone": (lawyer.phone if hasattr(lawyer, "phone") else "") if lawyer else "",
        } if lawyer else None,
        "events": [
            {
                "id": row.id,
                "title": row.title,
                "type": row.event_type,
                "starts_at": row.starts_at.isoformat() if row.starts_at else None,
                "court": row.court,
                "room": row.room,
            }
            for row in events
        ],
        "documents": [
            {
                "id": row.id,
                "filename": row.filename,
                "kind": row.kind,
                "size": row.size,
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in documents
        ],
        "invoices": [
            {
                "id": row.id,
                "number": row.number,
                "status": row.status,
                "total": row.total,
                "currency": row.currency,
                "due_at": row.due_at.isoformat() if row.due_at else None,
                "paid_at": row.paid_at.isoformat() if row.paid_at else None,
            }
            for row in invoices
        ],
        "signatures": [
            {
                "id": row.id,
                "title": row.title,
                "token": row.token,
                "status": row.status,
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in signatures
        ],
        "timeline": [
            {
                "id": row.id,
                "kind": row.kind,
                "title": row.title,
                "body": row.body or "",
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in timeline
        ],
    }


@router.get("/portal/{token}/documents/{document_id}/download")
async def portal_download(token: str, document_id: int, db: AsyncSession = Depends(get_db)):
    matter = await _portal_matter(db, token)
    row = (await db.execute(
        select(MatterDocument).where(
            MatterDocument.id == document_id,
            MatterDocument.matter_id == matter.id,
            MatterDocument.visible_to_client.is_(True),
        )
    )).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found")
    import os
    if not os.path.isfile(row.stored_path):
        raise HTTPException(status_code=404, detail="Document not found")
    return FileResponse(row.stored_path, media_type=row.mime or "application/octet-stream", filename=row.filename)


@router.post("/portal/{token}/review", status_code=201)
async def submit_review(token: str, payload: ReviewPayload, db: AsyncSession = Depends(get_db)):
    matter = await _portal_matter(db, token)
    if matter.status not in ("closed", "archived"):
        raise HTTPException(status_code=400, detail="You can review your lawyer once the file is closed")
    if payload.rating < 1 or payload.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    existing = (await db.execute(
        select(LawyerReview).where(
            LawyerReview.lawyer_id == matter.owner_id,
            LawyerReview.matter_id == matter.id,
        )
    )).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=409, detail="A review already exists for this file")
    review = LawyerReview(
        lawyer_id=matter.owner_id,
        author_id=matter.client_user_id or 0,
        matter_id=matter.id,
        rating=int(payload.rating),
        body=(payload.body or "").strip()[:4000] or None,
        is_verified=True,
    )
    db.add(review)
    add_activity(db, matter, None, "review", f"Client review received ({payload.rating}/5)")
    await db.commit()
    await db.refresh(review)
    return {"review": {"id": review.id, "rating": review.rating, "is_verified": True}}
