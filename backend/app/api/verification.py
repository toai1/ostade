"""Bar verification with evidence.

A self-declared bar number is not proof. A lawyer uploads their bar card (or a
certificate), an administrator compares it with the roll, and the decision is
stored with an expiry date. Approval unlocks posting when ``VERIFY_LAWYERS`` is
on; expiry is visible so a firm can chase renewals.
"""
from __future__ import annotations

import os
from datetime import datetime
from typing import Optional

import aiofiles
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user, require_lawyer
from app.core.audit import log_audit
from app.core.config import settings
from app.core.database import get_db
from app.core.security import is_admin
from app.models.legal import BarVerification
from app.models.user import User

router = APIRouter()


def _public(row: BarVerification) -> dict:
    return {
        "id": row.id,
        "bar_number": row.bar_number or "",
        "bar_association": row.bar_association or "",
        "status": row.status,
        "note": row.note or "",
        "reviewed_by": row.reviewed_by or "",
        "reviewed_at": row.reviewed_at.isoformat() if row.reviewed_at else None,
        "expires_at": row.expires_at.isoformat() if row.expires_at else None,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "has_card": bool(row.card_path),
    }


def _verification_dir(user_id: int) -> str:
    path = os.path.join(settings.UPLOAD_DIR, "verification", str(user_id))
    os.makedirs(path, exist_ok=True)
    return path


@router.get("/me")
async def my_verification(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(BarVerification)
        .where(BarVerification.user_id == current_user.id)
        .order_by(BarVerification.id.desc())
        .limit(20)
    )).scalars().all()
    latest = rows[0] if rows else None
    expired = bool(latest and latest.status == "approved" and latest.expires_at and latest.expires_at < datetime.utcnow())
    return {
        "is_verified": bool(current_user.is_verified) and not expired,
        "verification_required": bool(settings.VERIFY_LAWYERS),
        "expired": expired,
        "latest": _public(latest) if latest else None,
        "history": [_public(row) for row in rows],
    }


@router.post("/submit", status_code=201)
async def submit_verification(
    request: Request,
    bar_number: str = Form(...),
    bar_association: Optional[str] = Form(None),
    expires_at: Optional[datetime] = Form(None),
    card: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    number = (bar_number or "").strip()[:100]
    if len(number) < 2:
        raise HTTPException(status_code=400, detail="Enter your bar registration number")

    stored_path = None
    if card is not None:
        contents = await card.read()
        if contents:
            if len(contents) > 15 * 1024 * 1024:
                raise HTTPException(status_code=413, detail="The card image is limited to 15 MB")
            base = os.path.basename((card.filename or "card").replace("\\", "/"))
            safe = "".join(ch for ch in base if ch.isalnum() or ch in "._-")[:120] or "card"
            filename = f"{int(datetime.now().timestamp())}_{safe}"
            stored_path = os.path.join(_verification_dir(current_user.id), filename)
            async with aiofiles.open(stored_path, "wb") as handle:
                await handle.write(contents)

    row = BarVerification(
        user_id=current_user.id,
        bar_number=number,
        bar_association=(bar_association or "").strip()[:150] or None,
        card_path=stored_path,
        status="pending",
        expires_at=expires_at,
    )
    db.add(row)
    current_user.bar_number = number
    if not current_user.is_verified:
        current_user.is_verified = False
    await log_audit(db, current_user, "verification.submit", "user", current_user.id, {"bar": number}, request)
    await db.commit()
    await db.refresh(row)
    return {
        "verification": _public(row),
        "message": "Submitted. An administrator will check it against the roll.",
    }


@router.get("/{verification_id}/card")
async def verification_card(
    verification_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = (await db.execute(
        select(BarVerification).where(BarVerification.id == verification_id)
    )).scalar_one_or_none()
    if row is None or not row.card_path:
        raise HTTPException(status_code=404, detail="Card not found")
    if row.user_id != current_user.id and not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Not allowed")
    if not os.path.isfile(row.card_path):
        raise HTTPException(status_code=404, detail="Card not found")
    return FileResponse(row.card_path, media_type="application/octet-stream", filename=os.path.basename(row.card_path))


# ---------------------------------------------------------------------------
# Administration
# ---------------------------------------------------------------------------


def _require_admin(user: User) -> None:
    if not is_admin(user):
        raise HTTPException(status_code=403, detail="Administrator access required. Add the account to ADMIN_EMAILS.")


@router.get("/admin/queue")
async def verification_queue(
    status: str = Query("pending", pattern="^(pending|approved|rejected|all)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_admin(current_user)
    stmt = select(BarVerification, User).join(User, User.id == BarVerification.user_id)
    if status != "all":
        stmt = stmt.where(BarVerification.status == status)
    rows = (await db.execute(stmt.order_by(BarVerification.id.asc()).limit(300))).all()
    return {
        "items": [
            {
                **_public(row),
                "member": {
                    "id": user.id,
                    "username": user.username,
                    "full_name": user.full_name or user.username,
                    "email": user.email,
                    "jurisdiction": user.jurisdiction or "",
                    "is_verified": bool(user.is_verified),
                },
            }
            for row, user in rows
        ],
        "count": len(rows),
    }


@router.post("/admin/{verification_id}")
async def decide_verification(
    verification_id: int,
    request: Request,
    decision: str = Query(..., pattern="^(approve|reject)$"),
    note: Optional[str] = Query(None, max_length=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_admin(current_user)
    row = (await db.execute(
        select(BarVerification).where(BarVerification.id == verification_id)
    )).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Verification not found")
    member = (await db.execute(select(User).where(User.id == row.user_id))).scalar_one_or_none()
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")

    approved = decision == "approve"
    row.status = "approved" if approved else "rejected"
    row.note = (note or "").strip()[:500] or None
    row.reviewed_by = current_user.email[:255]
    row.reviewed_at = datetime.utcnow()
    member.is_verified = approved
    if approved:
        member.is_active = True
        if row.bar_number:
            member.bar_number = row.bar_number
    await log_audit(db, current_user, f"verification.{row.status}", "user", member.id, {"verification": row.id}, request)
    await db.commit()
    return {"verification": _public(row), "member": {"id": member.id, "is_verified": bool(member.is_verified)}}
