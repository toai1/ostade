"""Shared access rules for the practice module.

A matter is visible to its owner and to active members of the firm that owns it.
Only the owner, firm admins/owners and fellow lawyers can change it; assistants
and paralegals can read and add material but cannot close or delete a file.
"""
from __future__ import annotations

import secrets
from datetime import datetime
from typing import Iterable, Optional

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.legal import Firm, FirmMember, Matter, MatterActivity
from app.models.user import User

WRITE_ROLES = {"owner", "admin", "lawyer"}


async def firm_ids_for(db: AsyncSession, user_id: int) -> set[int]:
    rows = (await db.execute(
        select(FirmMember.firm_id).where(
            FirmMember.user_id == user_id,
            FirmMember.status == "active",
        )
    )).scalars().all()
    return set(rows)


async def active_firm(db: AsyncSession, user_id: int) -> Optional[Firm]:
    row = (await db.execute(
        select(Firm)
        .join(FirmMember, FirmMember.firm_id == Firm.id)
        .where(FirmMember.user_id == user_id, FirmMember.status == "active")
        .order_by(FirmMember.id.asc())
    )).scalars().first()
    return row


async def firm_role(db: AsyncSession, user_id: int, firm_id: Optional[int]) -> Optional[str]:
    if not firm_id:
        return None
    return (await db.execute(
        select(FirmMember.role).where(
            FirmMember.firm_id == firm_id,
            FirmMember.user_id == user_id,
            FirmMember.status == "active",
        )
    )).scalar_one_or_none()


async def visible_matter_stmt(db: AsyncSession, user: User):
    """A select() over the matters this user may read."""
    if (user.role or "lawyer") == "guest":
        return select(Matter).where(Matter.client_user_id == user.id)
    firm_ids = await firm_ids_for(db, user.id)
    clauses = [Matter.owner_id == user.id]
    if firm_ids:
        clauses.append(Matter.firm_id.in_(firm_ids))
    return select(Matter).where(or_(*clauses))


async def get_matter(db: AsyncSession, matter_id: int, user: User, write: bool = False) -> Matter:
    matter = (await db.execute(select(Matter).where(Matter.id == matter_id))).scalar_one_or_none()
    if matter is None:
        raise HTTPException(status_code=404, detail="Matter not found")
    if (user.role or "lawyer") == "guest":
        if matter.client_user_id != user.id:
            raise HTTPException(status_code=403, detail="This matter belongs to another client")
        if write:
            raise HTTPException(status_code=403, detail="Client accounts cannot edit a matter")
        return matter

    allowed = matter.owner_id == user.id
    role = None
    if not allowed and matter.firm_id:
        role = await firm_role(db, user.id, matter.firm_id)
        allowed = role is not None
    if not allowed:
        raise HTTPException(status_code=403, detail="This matter belongs to another practice")
    if write and matter.owner_id != user.id:
        if role not in WRITE_ROLES:
            raise HTTPException(status_code=403, detail="Your firm role is read-only for this matter")
    return matter


def new_token() -> str:
    return secrets.token_urlsafe(32)


def new_reference() -> str:
    return "MZ-" + "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))


def add_activity(
    db: AsyncSession,
    matter: Matter,
    actor: Optional[User],
    kind: str,
    title: str,
    body: Optional[str] = None,
) -> MatterActivity:
    row = MatterActivity(
        matter_id=matter.id,
        actor_id=getattr(actor, "id", None),
        actor_name=(getattr(actor, "full_name", None) or getattr(actor, "username", None) or "Client")[:200],
        kind=(kind or "note")[:40],
        title=(title or "")[:300],
        body=body,
    )
    db.add(row)
    return row


def matter_public(matter: Matter, **extra) -> dict:
    data = {
        "id": matter.id,
        "owner_id": matter.owner_id,
        "firm_id": matter.firm_id,
        "client_user_id": matter.client_user_id,
        "title": matter.title,
        "reference": matter.reference or "",
        "category": matter.category or "other",
        "status": matter.status or "active",
        "priority": matter.priority or "normal",
        "client_name": matter.client_name or "",
        "client_email": matter.client_email or "",
        "client_phone": matter.client_phone or "",
        "client_company": matter.client_company or "",
        "opposing_party": matter.opposing_party or "",
        "opposing_counsel": matter.opposing_counsel or "",
        "court": matter.court or "",
        "case_number": matter.case_number or "",
        "description": matter.description or "",
        "fee_type": matter.fee_type or "fixed",
        "fee_amount": matter.fee_amount or 0,
        "currency": matter.currency or "DZD",
        "portal_enabled": bool(matter.portal_enabled),
        "portal_token": matter.portal_token if matter.portal_enabled else None,
        "opened_at": matter.opened_at.isoformat() if matter.opened_at else None,
        "closed_at": matter.closed_at.isoformat() if matter.closed_at else None,
        "created_at": matter.created_at.isoformat() if matter.created_at else None,
        "updated_at": matter.updated_at.isoformat() if matter.updated_at else None,
    }
    data.update(extra)
    return data


def iso(value) -> Optional[str]:
    return value.isoformat() if value else None


def now() -> datetime:
    return datetime.utcnow()
