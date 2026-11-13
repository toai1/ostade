"""Direct messages between members.

Guests (people/companies) can message lawyers — that is the one channel that
keeps them in touch with the network. Lawyers can message other lawyers and,
when answering an enquiry, guests. Guest-to-guest messaging is blocked.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, func, case
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.api.auth import get_current_user, user_public
from app.models.user import User
from app.models.social import DirectMessage

router = APIRouter()


class MessagePayload(BaseModel):
    recipient: str  # username
    body: str


def peer_public(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name or user.username,
        "headline": user.headline or "Member",
        "role": user.role or "lawyer",
    }


async def resolve_recipient(db: AsyncSession, username: str, sender: User) -> User:
    recipient = (await db.execute(select(User).where(User.username == (username or "").strip()))).scalar_one_or_none()
    if not recipient:
        raise HTTPException(status_code=404, detail="That account does not exist")
    if recipient.id == sender.id:
        raise HTTPException(status_code=400, detail="You cannot message yourself")
    if (sender.role or "lawyer") != "lawyer" and (recipient.role or "lawyer") != "lawyer":
        raise HTTPException(status_code=403, detail="Guests can message lawyers only")
    return recipient


@router.post("")
async def send_message(payload: MessagePayload, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    body = (payload.body or "").strip()
    if not body:
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    recipient = await resolve_recipient(db, payload.recipient, current_user)

    message = DirectMessage(sender_id=current_user.id, recipient_id=recipient.id, body=body[:2000])
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return {"message": {
        "id": message.id,
        "body": message.body,
        "created_at": message.created_at.isoformat() if message.created_at else None,
    }}


@router.get("/conversations")
async def list_conversations(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    mine = DirectMessage.sender_id == current_user.id
    theirs = DirectMessage.recipient_id == current_user.id

    peer_ids = (await db.execute(
        select(case((mine, DirectMessage.recipient_id), else_=DirectMessage.sender_id))
        .where(or_(mine, theirs))
        .distinct()
    )).scalars().all()
    if not peer_ids:
        return {"conversations": []}

    peers = {u.id: u for u in (await db.execute(select(User).where(User.id.in_(peer_ids)))).scalars()}

    latest_rows = (await db.execute(
        select(DirectMessage).where(or_(mine, theirs)).order_by(DirectMessage.created_at.desc(), DirectMessage.id.desc())
    )).scalars().all()
    unread_rows = {row[0]: row[1] for row in (await db.execute(
        select(DirectMessage.sender_id, func.count(DirectMessage.id))
        .where(DirectMessage.recipient_id == current_user.id, DirectMessage.is_read == False)  # noqa: E712
        .group_by(DirectMessage.sender_id)
    )).all()}

    conversations = []
    seen = set()
    for msg in latest_rows:
        peer_id = msg.recipient_id if msg.sender_id == current_user.id else msg.sender_id
        if peer_id in seen:
            continue
        seen.add(peer_id)
        peer = peers.get(peer_id)
        if not peer:
            continue
        conversations.append({
            "peer": peer_public(peer),
            "last_message": msg.body[:120],
            "last_at": msg.created_at.isoformat() if msg.created_at else None,
            "outgoing": msg.sender_id == current_user.id,
            "unread": unread_rows.get(peer_id, 0),
        })
    return {"conversations": conversations}


@router.get("/unread-count")
async def unread_count(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    total = (await db.execute(
        select(func.count(DirectMessage.id)).where(
            DirectMessage.recipient_id == current_user.id, DirectMessage.is_read == False  # noqa: E712
        )
    )).scalar() or 0
    return {"unread": total}


@router.get("/{username}")
async def get_thread(username: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    peer = (await db.execute(select(User).where(User.username == (username or "").strip()))).scalar_one_or_none()
    if not peer:
        raise HTTPException(status_code=404, detail="That account does not exist")

    rows = (await db.execute(
        select(DirectMessage).where(or_(
            (DirectMessage.sender_id == current_user.id) & (DirectMessage.recipient_id == peer.id),
            (DirectMessage.sender_id == peer.id) & (DirectMessage.recipient_id == current_user.id),
        )).order_by(DirectMessage.created_at.asc(), DirectMessage.id.asc()).limit(500)
    )).scalars().all()

    for msg in rows:
        if msg.recipient_id == current_user.id and not msg.is_read:
            msg.is_read = True
    await db.commit()

    return {
        "peer": peer_public(peer),
        "messages": [{
            "id": m.id,
            "body": m.body,
            "outgoing": m.sender_id == current_user.id,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        } for m in rows],
    }
