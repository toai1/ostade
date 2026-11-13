"""Bar-supervision endpoints.

A bar association supervising Ostade needs two things it can point at: a list of
lawyers waiting to be checked against the roll, and a recorded decision for
each. Approval unlocks posting; rejection deactivates the account so it cannot
sign in or read the feed.

Access is limited to the accounts listed in ``ADMIN_EMAILS``.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user, user_public
from app.core.config import settings
from app.core.database import get_db
from app.core.notify import deliver_pending
from app.core.plans import effective_plan
from app.core.security import is_admin
from app.models.legal import AuditLog, ClientIntake, Firm, Matter, NotificationOutbox
from app.models.user import User

router = APIRouter()


def require_admin_account(user: User) -> User:
    if not is_admin(user):
        raise HTTPException(
            status_code=403,
            detail="Administrator access required. Add the account to ADMIN_EMAILS.",
        )
    return user


@router.get("/overview")
async def overview(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Small dashboard for the supervising body."""
    require_admin_account(current_user)
    rows = (await db.execute(
        select(User.role, User.is_verified, User.is_active, func.count(User.id))
        .group_by(User.role, User.is_verified, User.is_active)
    )).all()

    total = sum(row[3] for row in rows)
    lawyers = sum(row[3] for row in rows if (row[0] or "lawyer") == "lawyer")
    guests = total - lawyers
    pending = sum(row[3] for row in rows if (row[0] or "lawyer") == "lawyer" and not row[1])
    inactive = sum(row[3] for row in rows if not row[2])
    matters = (await db.execute(select(func.count(Matter.id)))).scalar() or 0
    firms = (await db.execute(select(func.count(Firm.id)))).scalar() or 0
    intakes = (await db.execute(
        select(func.count(ClientIntake.id)).where(ClientIntake.status == "new")
    )).scalar() or 0
    queued = (await db.execute(
        select(func.count(NotificationOutbox.id)).where(NotificationOutbox.status == "queued")
    )).scalar() or 0
    return {
        "members": total,
        "lawyers": lawyers,
        "guests": guests,
        "pending_verification": pending,
        "inactive": inactive,
        "matters": int(matters),
        "firms": int(firms),
        "new_intakes": int(intakes),
        "queued_notifications": int(queued),
        "supervised_by": sorted(settings.admin_emails()),
    }


@router.get("/verifications")
async def list_verifications(
    status: str = Query("pending", pattern="^(pending|verified|all)$"),
    limit: int = Query(200, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin_account(current_user)
    stmt = select(User).where((User.role == "lawyer") | (User.role.is_(None)))
    if status == "pending":
        stmt = stmt.where(User.is_verified.is_(False))
    elif status == "verified":
        stmt = stmt.where(User.is_verified.is_(True))
    stmt = stmt.order_by(User.created_at.asc(), User.id.asc()).limit(limit)
    members = (await db.execute(stmt)).scalars().all()

    return {
        "count": len(members),
        "members": [
            {
                **user_public(member),
                "email": member.email,
                "is_verified": bool(member.is_verified),
                "is_active": bool(member.is_active),
                "plan": effective_plan(member),
            }
            for member in members
        ],
    }


@router.post("/verifications/{user_id}")
async def decide_verification(
    user_id: int,
    decision: str = Query(..., pattern="^(approve|reject)$"),
    note: Optional[str] = Query(None, max_length=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Approve or reject a lawyer's bar membership."""
    require_admin_account(current_user)
    member = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")
    if (member.role or "lawyer") != "lawyer":
        raise HTTPException(status_code=400, detail="Guest accounts are not verified against the roll")

    approved = decision == "approve"
    member.is_verified = approved
    # A rejected applicant must not keep a working login; approval repairs it so
    # a mistaken decision can be reversed without touching the database.
    member.is_active = approved
    await db.commit()
    await db.refresh(member)

    return {
        "member": {
            **user_public(member),
            "email": member.email,
            "is_verified": bool(member.is_verified),
            "is_active": bool(member.is_active),
        },
        "decision": decision,
        "note": note,
        "decided_by": current_user.email,
    }


@router.get("/audit")
async def audit_trail(
    entity: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin_account(current_user)
    stmt = select(AuditLog)
    if entity:
        stmt = stmt.where(AuditLog.entity == entity)
    if action:
        stmt = stmt.where(AuditLog.action.ilike(f"%{action}%"))
    rows = (await db.execute(stmt.order_by(AuditLog.id.desc()).limit(limit))).scalars().all()
    return {
        "entries": [
            {
                "id": row.id,
                "actor": row.actor_email or "system",
                "action": row.action,
                "entity": row.entity,
                "entity_id": row.entity_id,
                "detail": row.detail or {},
                "ip": row.ip,
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in rows
        ],
        "count": len(rows),
    }


@router.get("/outbox")
async def notification_outbox(
    status: str = Query("all", pattern="^(queued|sent|failed|skipped|all)$"),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin_account(current_user)
    stmt = select(NotificationOutbox)
    if status != "all":
        stmt = stmt.where(NotificationOutbox.status == status)
    rows = (await db.execute(stmt.order_by(NotificationOutbox.id.desc()).limit(limit))).scalars().all()
    return {
        "messages": [
            {
                "id": row.id,
                "channel": row.channel,
                "recipient": row.recipient,
                "subject": row.subject,
                "status": row.status,
                "provider": row.provider,
                "error": row.error,
                "entity": row.entity,
                "entity_id": row.entity_id,
                "created_at": row.created_at.isoformat() if row.created_at else None,
                "sent_at": row.sent_at.isoformat() if row.sent_at else None,
            }
            for row in rows
        ],
        "count": len(rows),
    }


@router.post("/notifications/dispatch")
async def dispatch_notifications(
    limit: int = Query(25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    require_admin_account(current_user)
    return await deliver_pending(db, limit)
