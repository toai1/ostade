"""Matters (cases): the spine of the practice module.

A matter links the client, the court, documents, deadlines, invoices, signatures
and the timeline in one place. Every query is scoped by ``core.practice`` so a
firm member sees the firm's files and nobody else does.
"""
from __future__ import annotations

import os
import secrets
from datetime import datetime, timedelta
from typing import Optional

import aiofiles
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user, require_lawyer
from app.api.schedule import CASE_CATEGORIES, CATEGORY_MAP, EventPayload, apply_payload, event_public
from app.core.audit import log_audit
from app.core.config import settings
from app.core.database import get_db
from app.core.deadlines import DEADLINE_PRESETS, compute_deadline
from app.core.practice import (
    add_activity,
    firm_role,
    get_matter,
    matter_public,
    new_reference,
    new_token,
    now,
    visible_matter_stmt,
)
from app.models.legal import (
    Invoice,
    Matter,
    MatterActivity,
    MatterDocument,
    SignatureRequest,
)
from app.models.schedule import CaseEvent
from app.models.user import User

router = APIRouter()

MATTER_STATUSES = [
    {"id": "intake", "label": "Intake"},
    {"id": "active", "label": "Active"},
    {"id": "pending", "label": "Pending"},
    {"id": "hearing", "label": "At hearing"},
    {"id": "closed", "label": "Closed"},
    {"id": "archived", "label": "Archived"},
]
STATUS_IDS = {item["id"] for item in MATTER_STATUSES}
PRIORITIES = ["low", "normal", "high", "critical"]
DOCUMENT_KINDS = ["pleading", "evidence", "contract", "correspondence", "court", "invoice", "other"]
MAX_DOCUMENT = 100 * 1024 * 1024  # 100 MB per matter document


class MatterPayload(BaseModel):
    title: str
    reference: Optional[str] = None
    category: Optional[str] = "other"
    status: Optional[str] = "active"
    priority: Optional[str] = "normal"
    client_name: Optional[str] = None
    client_email: Optional[str] = None
    client_phone: Optional[str] = None
    client_company: Optional[str] = None
    client_user_id: Optional[int] = None
    opposing_party: Optional[str] = None
    opposing_counsel: Optional[str] = None
    court: Optional[str] = None
    case_number: Optional[str] = None
    description: Optional[str] = None
    fee_type: Optional[str] = "fixed"
    fee_amount: Optional[float] = 0
    currency: Optional[str] = "DZD"
    firm_id: Optional[int] = None


class NotePayload(BaseModel):
    title: Optional[str] = "Note"
    body: str
    kind: Optional[str] = "note"


class DeadlinePayload(BaseModel):
    preset_id: Optional[str] = None
    days: Optional[int] = None
    from_date: Optional[datetime] = None
    business_days: Optional[bool] = False
    title: Optional[str] = None
    create_event: Optional[bool] = True


class ConflictPayload(BaseModel):
    names: list[str] = []


def _clean(value: Optional[str], limit: int) -> Optional[str]:
    text = (value or "").strip()
    return text[:limit] or None


async def _unique_reference(db: AsyncSession) -> str:
    for _ in range(20):
        candidate = new_reference()
        found = await db.execute(select(Matter.id).where(Matter.reference == candidate))
        if found.scalar_one_or_none() is None:
            return candidate
    return new_reference()


def _safe_filename(name: str) -> str:
    base = os.path.basename((name or "document").replace("\\", "/"))
    cleaned = "".join(ch for ch in base if ch.isalnum() or ch in " ._-()[]").strip()
    return cleaned[:180] or "document"


def _matter_docs_dir(matter_id: int) -> str:
    path = os.path.join(settings.UPLOAD_DIR, "matters", str(matter_id))
    os.makedirs(path, exist_ok=True)
    return path


def _resolve_in_dir(directory: str, name: str) -> str:
    root = os.path.realpath(directory)
    candidate = os.path.realpath(os.path.join(root, os.path.basename(name)))
    if os.path.commonpath([candidate, root]) != root or not os.path.isfile(candidate):
        raise HTTPException(status_code=404, detail="Document not found")
    return candidate


def _document_public(row: MatterDocument) -> dict:
    return {
        "id": row.id,
        "matter_id": row.matter_id,
        "filename": row.filename,
        "mime": row.mime or "application/octet-stream",
        "size": row.size or 0,
        "kind": row.kind or "other",
        "note": row.note or "",
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def _activity_public(row: MatterActivity) -> dict:
    return {
        "id": row.id,
        "kind": row.kind,
        "title": row.title,
        "body": row.body or "",
        "actor": row.actor_name or "System",
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


@router.get("/meta")
async def matter_meta(current_user: User = Depends(get_current_user)):
    return {
        "statuses": MATTER_STATUSES,
        "priorities": PRIORITIES,
        "categories": CASE_CATEGORIES,
        "document_kinds": DOCUMENT_KINDS,
        "deadline_presets": DEADLINE_PRESETS,
        "currency": "DZD",
    }


@router.get("/deadline-presets")
async def deadline_presets(current_user: User = Depends(get_current_user)):
    return {"presets": DEADLINE_PRESETS}


@router.get("/summary")
async def practice_summary(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await require_lawyer(current_user)
    base = await visible_matter_stmt(db, current_user)
    matters = (await db.execute(base.order_by(Matter.updated_at.desc()).limit(500))).scalars().all()
    ids = [m.id for m in matters]

    upcoming = []
    if ids:
        upcoming = (await db.execute(
            select(CaseEvent)
            .where(
                CaseEvent.matter_id.in_(ids),
                CaseEvent.starts_at >= now(),
                CaseEvent.status == "scheduled",
            )
            .order_by(CaseEvent.starts_at.asc())
            .limit(6)
        )).scalars().all()

    unpaid_total = 0.0
    if ids:
        unpaid_total = (await db.execute(
            select(func.coalesce(func.sum(Invoice.total), 0)).where(
                Invoice.matter_id.in_(ids),
                Invoice.status.in_(("sent", "overdue")),
            )
        )).scalar() or 0

    pending_signatures = 0
    if ids:
        pending_signatures = (await db.execute(
            select(func.count(SignatureRequest.id)).where(
                SignatureRequest.matter_id.in_(ids),
                SignatureRequest.status == "pending",
            )
        )).scalar() or 0

    counts = {}
    for matter in matters:
        counts[matter.status or "active"] = counts.get(matter.status or "active", 0) + 1

    return {
        "total": len(matters),
        "by_status": counts,
        "active": sum(1 for m in matters if (m.status or "active") in ("active", "hearing", "pending")),
        "unpaid_total": float(unpaid_total),
        "currency": matters[0].currency if matters else "DZD",
        "pending_signatures": int(pending_signatures),
        "upcoming": [
            {
                **event_public(event),
                "matter_title": next((m.title for m in matters if m.id == event.matter_id), ""),
            }
            for event in upcoming
        ],
    }


@router.get("")
async def list_matters(
    status: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    stmt = await visible_matter_stmt(db, current_user)
    if status and status in STATUS_IDS:
        stmt = stmt.where(Matter.status == status)
    if category and category in CATEGORY_MAP:
        stmt = stmt.where(Matter.category == category)
    if q:
        needle = f"%{q.strip()}%"
        stmt = stmt.where(or_(
            Matter.title.ilike(needle),
            Matter.reference.ilike(needle),
            Matter.client_name.ilike(needle),
            Matter.client_company.ilike(needle),
            Matter.opposing_party.ilike(needle),
            Matter.case_number.ilike(needle),
            Matter.court.ilike(needle),
        ))
    matters = (await db.execute(stmt.order_by(Matter.updated_at.desc()).limit(limit))).scalars().all()
    ids = [m.id for m in matters]

    doc_counts, event_counts = {}, {}
    if ids:
        for row in (await db.execute(
            select(MatterDocument.matter_id, func.count(MatterDocument.id))
            .where(MatterDocument.matter_id.in_(ids))
            .group_by(MatterDocument.matter_id)
        )).all():
            doc_counts[row[0]] = row[1]
        for row in (await db.execute(
            select(CaseEvent.matter_id, func.count(CaseEvent.id))
            .where(CaseEvent.matter_id.in_(ids), CaseEvent.status == "scheduled", CaseEvent.starts_at >= now())
            .group_by(CaseEvent.matter_id)
        )).all():
            event_counts[row[0]] = row[1]

    return {
        "matters": [
            matter_public(
                matter,
                document_count=doc_counts.get(matter.id, 0),
                upcoming_count=event_counts.get(matter.id, 0),
            )
            for matter in matters
        ],
        "count": len(matters),
    }


@router.post("", status_code=201)
async def create_matter(
    payload: MatterPayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    title = _clean(payload.title, 240)
    if not title or len(title) < 2:
        raise HTTPException(status_code=400, detail="Give the matter a title of at least 2 characters")
    category = payload.category if payload.category in CATEGORY_MAP else "other"
    status = payload.status if payload.status in STATUS_IDS else "active"
    priority = payload.priority if payload.priority in PRIORITIES else "normal"

    if payload.firm_id is not None:
        if (await firm_role(db, current_user.id, payload.firm_id)) not in ("owner", "admin", "lawyer"):
            raise HTTPException(status_code=403, detail="You are not an active lawyer in that firm")

    matter = Matter(
        owner_id=current_user.id,
        firm_id=payload.firm_id,
        client_user_id=payload.client_user_id,
        title=title,
        reference=_clean(payload.reference, 60) or await _unique_reference(db),
        category=category,
        status=status,
        priority=priority,
        client_name=_clean(payload.client_name, 200),
        client_email=_clean(payload.client_email, 255),
        client_phone=_clean(payload.client_phone, 60),
        client_company=_clean(payload.client_company, 200),
        opposing_party=_clean(payload.opposing_party, 240),
        opposing_counsel=_clean(payload.opposing_counsel, 240),
        court=_clean(payload.court, 200),
        case_number=_clean(payload.case_number, 120),
        description=_clean(payload.description, 8000),
        fee_type=(payload.fee_type or "fixed")[:20],
        fee_amount=max(0, float(payload.fee_amount or 0)),
        currency=_clean(payload.currency, 10) or "DZD",
        portal_token=new_token(),
    )
    db.add(matter)
    await db.flush()
    add_activity(db, matter, current_user, "created", "Matter opened", f"{title} ({matter.reference})")
    await log_audit(db, current_user, "matter.create", "matter", matter.id, {"title": title}, request)
    await db.commit()
    await db.refresh(matter)
    return {"matter": matter_public(matter)}


@router.get("/{matter_id}")
async def get_matter_detail(
    matter_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user)
    docs = (await db.execute(
        select(func.count(MatterDocument.id)).where(MatterDocument.matter_id == matter.id)
    )).scalar() or 0
    upcoming = (await db.execute(
        select(CaseEvent)
        .where(CaseEvent.matter_id == matter.id, CaseEvent.status == "scheduled", CaseEvent.starts_at >= now())
        .order_by(CaseEvent.starts_at.asc())
        .limit(5)
    )).scalars().all()
    invoices = (await db.execute(
        select(func.count(Invoice.id), func.coalesce(func.sum(Invoice.total), 0))
        .where(Invoice.matter_id == matter.id, Invoice.status.in_(("sent", "overdue")))
    )).first()
    signatures = (await db.execute(
        select(func.count(SignatureRequest.id))
        .where(SignatureRequest.matter_id == matter.id, SignatureRequest.status == "pending")
    )).scalar() or 0
    activity = (await db.execute(
        select(MatterActivity)
        .where(MatterActivity.matter_id == matter.id)
        .order_by(MatterActivity.id.desc())
        .limit(12)
    )).scalars().all()

    return {
        "matter": matter_public(
            matter,
            document_count=int(docs),
            pending_invoices=invoices[0] if invoices else 0,
            unpaid_total=float(invoices[1] if invoices else 0),
            pending_signatures=int(signatures),
        ),
        "upcoming": [event_public(event) for event in upcoming],
        "activity": [_activity_public(row) for row in activity],
    }


@router.put("/{matter_id}")
async def update_matter(
    matter_id: int,
    payload: MatterPayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user, write=True)
    title = _clean(payload.title, 240)
    if not title or len(title) < 2:
        raise HTTPException(status_code=400, detail="Give the matter a title of at least 2 characters")

    previous_status = matter.status
    matter.title = title
    matter.reference = _clean(payload.reference, 60) or matter.reference
    matter.category = payload.category if payload.category in CATEGORY_MAP else matter.category
    matter.status = payload.status if payload.status in STATUS_IDS else matter.status
    matter.priority = payload.priority if payload.priority in PRIORITIES else matter.priority
    matter.client_name = _clean(payload.client_name, 200)
    matter.client_email = _clean(payload.client_email, 255)
    matter.client_phone = _clean(payload.client_phone, 60)
    matter.client_company = _clean(payload.client_company, 200)
    matter.opposing_party = _clean(payload.opposing_party, 240)
    matter.opposing_counsel = _clean(payload.opposing_counsel, 240)
    matter.court = _clean(payload.court, 200)
    matter.case_number = _clean(payload.case_number, 120)
    matter.description = _clean(payload.description, 8000)
    matter.fee_type = (payload.fee_type or matter.fee_type or "fixed")[:20]
    matter.fee_amount = max(0, float(payload.fee_amount or 0))
    matter.currency = _clean(payload.currency, 10) or matter.currency
    if payload.firm_id is not None:
        matter.firm_id = payload.firm_id
    if matter.status == "closed" and previous_status != "closed":
        matter.closed_at = now()
    elif matter.status != "closed":
        matter.closed_at = None

    if matter.status != previous_status:
        add_activity(db, matter, current_user, "status", f"Status changed to {matter.status}")
    await log_audit(db, current_user, "matter.update", "matter", matter.id, {"status": matter.status}, request)
    await db.commit()
    await db.refresh(matter)
    return {"matter": matter_public(matter)}


@router.delete("/{matter_id}", status_code=204)
async def archive_matter(
    matter_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user, write=True)
    matter.status = "archived"
    matter.closed_at = now()
    add_activity(db, matter, current_user, "status", "Matter archived")
    await log_audit(db, current_user, "matter.archive", "matter", matter.id, {}, request)
    await db.commit()
    return None


@router.get("/{matter_id}/timeline")
async def matter_timeline(
    matter_id: int,
    limit: int = Query(100, ge=1, le=300),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user)
    rows = (await db.execute(
        select(MatterActivity)
        .where(MatterActivity.matter_id == matter.id)
        .order_by(MatterActivity.id.desc())
        .limit(limit)
    )).scalars().all()
    return {"activity": [_activity_public(row) for row in rows]}


@router.post("/{matter_id}/notes", status_code=201)
async def add_note(
    matter_id: int,
    payload: NotePayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user, write=True)
    body = (payload.body or "").strip()
    if len(body) < 1:
        raise HTTPException(status_code=400, detail="Write a note first")
    row = add_activity(
        db, matter, current_user,
        (payload.kind or "note")[:40],
        (payload.title or "Note").strip()[:300],
        body[:8000],
    )
    await log_audit(db, current_user, "matter.note", "matter", matter.id, {}, request)
    await db.commit()
    await db.refresh(row)
    return {"activity": _activity_public(row)}


@router.get("/{matter_id}/documents")
async def list_documents(
    matter_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user)
    rows = (await db.execute(
        select(MatterDocument)
        .where(MatterDocument.matter_id == matter.id)
        .order_by(MatterDocument.id.desc())
    )).scalars().all()
    return {"documents": [_document_public(row) for row in rows]}


@router.post("/{matter_id}/documents", status_code=201)
async def upload_document(
    matter_id: int,
    request: Request,
    file: UploadFile = File(...),
    kind: str = Form("other"),
    note: Optional[str] = Form(None),
    visible_to_client: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user, write=True)
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="The uploaded file is empty")
    if len(contents) > MAX_DOCUMENT:
        raise HTTPException(status_code=413, detail="Documents are limited to 100 MB")

    directory = _matter_docs_dir(matter.id)
    original = _safe_filename(file.filename or "document")
    stored = f"{int(datetime.now().timestamp())}_{secrets.token_hex(4)}_{original}"
    path = os.path.join(directory, stored)
    async with aiofiles.open(path, "wb") as handle:
        await handle.write(contents)

    row = MatterDocument(
        matter_id=matter.id,
        uploaded_by=current_user.id,
        filename=original,
        stored_path=path,
        mime=file.content_type or "application/octet-stream",
        size=len(contents),
        kind=kind if kind in DOCUMENT_KINDS else "other",
        note=(note or "").strip()[:500] or None,
        visible_to_client=bool(visible_to_client),
    )
    db.add(row)
    add_activity(db, matter, current_user, "document", f"Document added: {original}", (note or "")[:500] or None)
    await log_audit(db, current_user, "matter.document.add", "matter", matter.id, {"filename": original}, request)
    await db.commit()
    await db.refresh(row)
    return {"document": _document_public(row)}


@router.get("/{matter_id}/documents/{document_id}/download")
async def download_document(
    matter_id: int,
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user)
    row = (await db.execute(
        select(MatterDocument).where(
            MatterDocument.id == document_id,
            MatterDocument.matter_id == matter.id,
        )
    )).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found")
    path = _resolve_in_dir(_matter_docs_dir(matter.id), os.path.basename(row.stored_path))
    return FileResponse(path, media_type=row.mime or "application/octet-stream", filename=row.filename)


@router.delete("/{matter_id}/documents/{document_id}", status_code=204)
async def delete_document(
    matter_id: int,
    document_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user, write=True)
    row = (await db.execute(
        select(MatterDocument).where(
            MatterDocument.id == document_id,
            MatterDocument.matter_id == matter.id,
        )
    )).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found")
    try:
        os.remove(row.stored_path)
    except OSError:
        pass
    filename = row.filename
    await db.delete(row)
    add_activity(db, matter, current_user, "document", f"Document removed: {filename}")
    await log_audit(db, current_user, "matter.document.delete", "matter", matter.id, {"filename": filename}, request)
    await db.commit()
    return None


@router.get("/{matter_id}/events")
async def matter_events(
    matter_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user)
    rows = (await db.execute(
        select(CaseEvent)
        .where(CaseEvent.matter_id == matter.id)
        .order_by(CaseEvent.starts_at.asc())
        .limit(200)
    )).scalars().all()
    return {"events": [event_public(row) for row in rows], "count": len(rows)}


@router.post("/{matter_id}/events", status_code=201)
async def create_matter_event(
    matter_id: int,
    payload: EventPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user, write=True)
    event = CaseEvent(user_id=current_user.id, matter_id=matter.id)
    payload.matter_id = matter.id
    apply_payload(event, payload)
    if not event.case_number and matter.case_number:
        event.case_number = matter.case_number
    if not event.client_name and matter.client_name:
        event.client_name = matter.client_name
    if not event.court and matter.court:
        event.court = matter.court
    db.add(event)
    add_activity(db, matter, current_user, "event", f"{event.event_type} scheduled: {event.title}")
    await db.commit()
    await db.refresh(event)
    return {"event": event_public(event)}


@router.post("/{matter_id}/deadlines", status_code=201)
async def create_deadline(
    matter_id: int,
    payload: DeadlinePayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user, write=True)
    start = payload.from_date or now()
    try:
        computed = compute_deadline(
            start,
            preset_id=payload.preset_id,
            days=payload.days,
            business_days=bool(payload.business_days),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    event = None
    if payload.create_event:
        due = datetime.fromisoformat(computed["due"])
        event = CaseEvent(
            user_id=current_user.id,
            matter_id=matter.id,
            title=(payload.title or computed["label"])[:200],
            category=matter.category or "other",
            event_type="deadline",
            case_number=matter.case_number,
            client_name=matter.client_name,
            court=matter.court,
            starts_at=due,
            duration_minutes=30,
            priority="high",
            reminder_minutes=10080,
            notes=computed["note"],
        )
        db.add(event)
        add_activity(db, matter, current_user, "deadline", f"Deadline set: {event.title} — {computed['due'][:10]}")
    await db.commit()
    if event is not None:
        await db.refresh(event)
    return {
        "deadline": computed,
        "event": event_public(event) if event is not None else None,
    }


@router.post("/{matter_id}/portal")
async def enable_portal(
    matter_id: int,
    request: Request,
    enabled: bool = Query(True),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user, write=True)
    if not matter.portal_token:
        matter.portal_token = new_token()
    matter.portal_enabled = bool(enabled)
    if enabled:
        add_activity(db, matter, current_user, "portal", "Client portal link enabled")
    await log_audit(db, current_user, "matter.portal", "matter", matter.id, {"enabled": bool(enabled)}, request)
    await db.commit()
    base = (getattr(settings, "WEB_BASE_URL", "") or settings.PUBLIC_ORIGIN or str(request.base_url)).rstrip("/")
    return {
        "portal_enabled": bool(matter.portal_enabled),
        "token": matter.portal_token if matter.portal_enabled else None,
        "link": f"{base}/portal/?t={matter.portal_token}" if matter.portal_enabled else None,
    }


@router.get("/{matter_id}/invoices")
async def matter_invoices(
    matter_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user)
    rows = (await db.execute(
        select(Invoice).where(Invoice.matter_id == matter.id).order_by(Invoice.id.desc())
    )).scalars().all()
    return {
        "invoices": [
            {
                "id": row.id,
                "number": row.number,
                "status": row.status,
                "total": row.total,
                "currency": row.currency,
                "issued_at": row.issued_at.isoformat() if row.issued_at else None,
                "due_at": row.due_at.isoformat() if row.due_at else None,
                "paid_at": row.paid_at.isoformat() if row.paid_at else None,
            }
            for row in rows
        ]
    }


@router.get("/{matter_id}/signatures")
async def matter_signatures(
    matter_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    matter = await get_matter(db, matter_id, current_user)
    rows = (await db.execute(
        select(SignatureRequest)
        .where(SignatureRequest.matter_id == matter.id)
        .order_by(SignatureRequest.id.desc())
    )).scalars().all()
    return {
        "signatures": [
            {
                "id": row.id,
                "token": row.token,
                "title": row.title,
                "signer_name": row.signer_name,
                "signer_email": row.signer_email,
                "status": row.status,
                "signed_at": row.signed_at.isoformat() if row.signed_at else None,
                "content_hash": row.content_hash,
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in rows
        ]
    }


@router.post("/conflicts/check")
async def conflict_check(
    payload: ConflictPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """A lightweight conflicts check over the practice's own matters.

    It is intentionally transparent: it reports the matches and leaves the
    professional judgement to the lawyer.
    """
    await require_lawyer(current_user)
    names = [name.strip() for name in (payload.names or []) if name and name.strip()]
    if not names:
        raise HTTPException(status_code=400, detail="Provide at least one name to check")
    stmt = await visible_matter_stmt(db, current_user)
    clauses = []
    for name in names[:10]:
        needle = f"%{name}%"
        clauses.extend([
            Matter.client_name.ilike(needle),
            Matter.client_company.ilike(needle),
            Matter.opposing_party.ilike(needle),
            Matter.opposing_counsel.ilike(needle),
        ])
    rows = (await db.execute(stmt.where(or_(*clauses)).limit(50))).scalars().all()
    return {
        "checked": names,
        "matches": [
            {
                "matter": matter_public(row),
                "matched_on": [
                    label for label, value in (
                        ("client", row.client_name),
                        ("company", row.client_company),
                        ("opposing party", row.opposing_party),
                        ("opposing counsel", row.opposing_counsel),
                    )
                    if value and any(name.lower() in value.lower() for name in names)
                ],
            }
            for row in rows
        ],
        "count": len(rows),
        "note": "Matches come from this practice's own records only. Add an external conflict database before relying on this as a full screen.",
    }
