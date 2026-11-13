"""Firms and teams: seats, roles and shared files.

A firm is what turns per-lawyer subscriptions into a seat-based business. The
owner creates the firm, invites colleagues by email or invite code, and every
active member sees the firm's matters. Roles decide who can change them.
"""
from __future__ import annotations

import secrets
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user, user_public
from app.core.audit import log_audit
from app.core.database import get_db
from app.core.practice import active_firm, firm_ids_for, firm_role
from app.models.legal import Firm, FirmMember, Invoice, Matter
from app.models.user import User

router = APIRouter()

ROLES = ("owner", "admin", "lawyer", "paralegal", "assistant")
MANAGE_ROLES = ("owner", "admin")


class FirmPayload(BaseModel):
    name: str
    city: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    bar_association: Optional[str] = None
    description: Optional[str] = None


class InvitePayload(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = "lawyer"
    title: Optional[str] = None


class MemberPayload(BaseModel):
    role: Optional[str] = None
    title: Optional[str] = None
    status: Optional[str] = None


def _firm_public(firm: Firm, member_count: int = 0, my_role: Optional[str] = None) -> dict:
    return {
        "id": firm.id,
        "name": firm.name,
        "owner_id": firm.owner_id,
        "city": firm.city or "",
        "address": firm.address or "",
        "phone": firm.phone or "",
        "email": firm.email or "",
        "website": firm.website or "",
        "bar_association": firm.bar_association or "",
        "description": firm.description or "",
        "invite_code": firm.invite_code,
        "member_count": member_count,
        "my_role": my_role,
        "created_at": firm.created_at.isoformat() if firm.created_at else None,
    }


async def _require_manager(db: AsyncSession, user: User, firm_id: int) -> tuple[Firm, str]:
    firm = (await db.execute(select(Firm).where(Firm.id == firm_id))).scalar_one_or_none()
    if firm is None:
        raise HTTPException(status_code=404, detail="Firm not found")
    role = await firm_role(db, user.id, firm_id)
    if role not in MANAGE_ROLES:
        raise HTTPException(status_code=403, detail="Only the firm owner or an admin can do this")
    return firm, role


async def _members(db: AsyncSession, firm_id: int) -> list[dict]:
    rows = (await db.execute(
        select(FirmMember, User)
        .outerjoin(User, User.id == FirmMember.user_id)
        .where(FirmMember.firm_id == firm_id, FirmMember.status != "removed")
        .order_by(FirmMember.id.asc())
    )).all()
    result = []
    for member, user in rows:
        result.append({
            "id": member.id,
            "user_id": member.user_id,
            "email": (user.email if user else member.invited_email) or "",
            "username": user.username if user else "",
            "full_name": (user.full_name or user.username) if user else (member.invited_email or "Invited"),
            "role": member.role,
            "title": member.title or "",
            "status": member.status,
            "is_verified": bool(user.is_verified) if user else False,
            "joined_at": member.created_at.isoformat() if member.created_at else None,
        })
    return result


@router.get("/mine")
async def my_firm(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    firm = await active_firm(db, current_user.id)
    if firm is None:
        return {"firm": None, "members": [], "stats": None}
    members = await _members(db, firm.id)
    role = await firm_role(db, current_user.id, firm.id)
    ids = [m["user_id"] for m in members if m["user_id"]]
    matters = (await db.execute(select(func.count(Matter.id)).where(Matter.firm_id == firm.id))).scalar() or 0
    open_matters = (await db.execute(
        select(func.count(Matter.id)).where(
            Matter.firm_id == firm.id,
            Matter.status.in_(("active", "pending", "hearing", "intake")),
        )
    )).scalar() or 0
    outstanding = (await db.execute(
        select(func.coalesce(func.sum(Invoice.total), 0)).where(
            Invoice.user_id.in_(ids) if ids else Invoice.user_id == -1,
            Invoice.status.in_(("sent", "overdue")),
        )
    )).scalar() or 0
    return {
        "firm": _firm_public(firm, len(members), role),
        "members": members,
        "stats": {
            "matters": int(matters),
            "open_matters": int(open_matters),
            "members": len(members),
            "outstanding": float(outstanding),
            "currency": "DZD",
        },
    }


@router.post("", status_code=201)
async def create_firm(
    payload: FirmPayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    name = (payload.name or "").strip()
    if len(name) < 2:
        raise HTTPException(status_code=400, detail="Give the firm a name")
    existing = await active_firm(db, current_user.id)
    if existing is not None:
        raise HTTPException(status_code=409, detail="You already belong to a firm")

    firm = Firm(
        name=name[:200],
        owner_id=current_user.id,
        city=(payload.city or "").strip()[:120] or None,
        address=(payload.address or "").strip()[:300] or None,
        phone=(payload.phone or "").strip()[:60] or None,
        email=(payload.email or "").strip()[:255] or None,
        website=(payload.website or "").strip()[:300] or None,
        bar_association=(payload.bar_association or "").strip()[:150] or None,
        description=(payload.description or "").strip()[:4000] or None,
        invite_code=secrets.token_hex(5).upper(),
    )
    db.add(firm)
    await db.flush()
    db.add(FirmMember(firm_id=firm.id, user_id=current_user.id, role="owner", status="active"))
    current_user.firm_name = firm.name
    await log_audit(db, current_user, "firm.create", "firm", firm.id, {"name": firm.name}, request)
    await db.commit()
    await db.refresh(firm)
    return {"firm": _firm_public(firm, 1, "owner")}


@router.put("/{firm_id}")
async def update_firm(
    firm_id: int,
    payload: FirmPayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    firm, _role = await _require_manager(db, current_user, firm_id)
    name = (payload.name or firm.name).strip()
    if len(name) < 2:
        raise HTTPException(status_code=400, detail="Give the firm a name")
    firm.name = name[:200]
    firm.city = (payload.city or "").strip()[:120] or firm.city
    firm.address = (payload.address or "").strip()[:300] or firm.address
    firm.phone = (payload.phone or "").strip()[:60] or firm.phone
    firm.email = (payload.email or "").strip()[:255] or firm.email
    firm.website = (payload.website or "").strip()[:300] or firm.website
    firm.bar_association = (payload.bar_association or "").strip()[:150] or firm.bar_association
    firm.description = (payload.description or "").strip()[:4000] or firm.description
    await log_audit(db, current_user, "firm.update", "firm", firm.id, {}, request)
    await db.commit()
    return {"firm": _firm_public(firm)}


@router.post("/{firm_id}/invite", status_code=201)
async def invite_member(
    firm_id: int,
    payload: InvitePayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    firm, _role = await _require_manager(db, current_user, firm_id)
    role = payload.role if payload.role in ROLES else "lawyer"
    if role == "owner":
        raise HTTPException(status_code=400, detail="A firm has one owner")
    email = (payload.email or "").strip().lower()
    if not email and role not in ("assistant", "paralegal"):
        raise HTTPException(status_code=400, detail="An email address is required")

    member = None
    user = None
    if email:
        user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
        if user is not None:
            member = (await db.execute(
                select(FirmMember).where(FirmMember.firm_id == firm.id, FirmMember.user_id == user.id)
            )).scalar_one_or_none()
        else:
            member = (await db.execute(
                select(FirmMember).where(FirmMember.firm_id == firm.id, FirmMember.invited_email == email)
            )).scalar_one_or_none()
    if member is not None:
        member.role = role
        member.title = (payload.title or "").strip()[:120] or member.title
        member.status = "active" if user is not None else "invited"
    else:
        member = FirmMember(
            firm_id=firm.id,
            user_id=user.id if user else None,
            invited_email=email or None,
            role=role,
            title=(payload.title or "").strip()[:120] or None,
            status="active" if user is not None else "invited",
        )
        db.add(member)
    if user is not None and not user.firm_name:
        user.firm_name = firm.name
    await log_audit(db, current_user, "firm.invite", "firm", firm.id, {"email": email, "role": role}, request)
    await db.commit()
    await db.refresh(member)
    return {
        "member": {
            "id": member.id,
            "email": email,
            "role": member.role,
            "status": member.status,
        },
        "invite_code": firm.invite_code,
        "invite_link": f"/firm/?join={firm.invite_code}",
    }


@router.post("/join")
async def join_firm(
    payload: dict,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    code = str((payload or {}).get("invite_code") or "").strip().upper()
    if not code:
        raise HTTPException(status_code=400, detail="Enter the firm invite code")
    firm = (await db.execute(select(Firm).where(Firm.invite_code == code))).scalar_one_or_none()
    if firm is None:
        raise HTTPException(status_code=404, detail="That invite code is not valid")

    existing = (await db.execute(
        select(FirmMember).where(FirmMember.firm_id == firm.id, FirmMember.user_id == current_user.id)
    )).scalar_one_or_none()
    if existing is None:
        existing = (await db.execute(
            select(FirmMember).where(
                FirmMember.firm_id == firm.id,
                FirmMember.invited_email == (current_user.email or "").lower(),
            )
        )).scalar_one_or_none()
    if existing is None:
        existing = FirmMember(firm_id=firm.id, user_id=current_user.id, role="lawyer", status="active")
        db.add(existing)
    else:
        existing.user_id = current_user.id
        existing.status = "active"
        existing.invited_email = None
    if not current_user.firm_name:
        current_user.firm_name = firm.name
    await log_audit(db, current_user, "firm.join", "firm", firm.id, {}, request)
    await db.commit()
    return {"firm": _firm_public(firm, 0, existing.role)}


@router.get("/{firm_id}/members")
async def list_members(
    firm_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    role = await firm_role(db, current_user.id, firm_id)
    if role is None:
        raise HTTPException(status_code=403, detail="You are not a member of this firm")
    return {"members": await _members(db, firm_id), "my_role": role}


@router.put("/{firm_id}/members/{member_id}")
async def update_member(
    firm_id: int,
    member_id: int,
    payload: MemberPayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    firm, _role = await _require_manager(db, current_user, firm_id)
    member = (await db.execute(
        select(FirmMember).where(FirmMember.id == member_id, FirmMember.firm_id == firm.id)
    )).scalar_one_or_none()
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")
    if member.role == "owner" and (payload.role or "").lower() != "owner":
        raise HTTPException(status_code=400, detail="The owner role cannot be removed")
    if payload.role is not None:
        if payload.role not in ROLES:
            raise HTTPException(status_code=400, detail="Unknown role")
        if payload.role == "owner":
            raise HTTPException(status_code=400, detail="Transfer of ownership is not supported yet")
        member.role = payload.role
    if payload.title is not None:
        member.title = payload.title.strip()[:120] or None
    if payload.status in ("active", "invited", "removed"):
        member.status = payload.status
    await log_audit(db, current_user, "firm.member.update", "firm", firm.id, {"member": member_id}, request)
    await db.commit()
    return {"member_id": member.id, "role": member.role, "status": member.status}


@router.delete("/{firm_id}/members/{member_id}", status_code=204)
async def remove_member(
    firm_id: int,
    member_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    firm, _role = await _require_manager(db, current_user, firm_id)
    member = (await db.execute(
        select(FirmMember).where(FirmMember.id == member_id, FirmMember.firm_id == firm.id)
    )).scalar_one_or_none()
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")
    if member.role == "owner":
        raise HTTPException(status_code=400, detail="The owner cannot be removed")
    member.status = "removed"
    await log_audit(db, current_user, "firm.member.remove", "firm", firm.id, {"member": member_id}, request)
    await db.commit()
    return None


@router.post("/{firm_id}/invite-code")
async def rotate_invite_code(
    firm_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    firm, _role = await _require_manager(db, current_user, firm_id)
    firm.invite_code = secrets.token_hex(5).upper()
    await log_audit(db, current_user, "firm.invite_code.rotate", "firm", firm.id, {}, request)
    await db.commit()
    return {"invite_code": firm.invite_code}
