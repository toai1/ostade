"""Reviews of lawyers.

Trust in a legal network lives or dies on verified feedback. A review submitted
by a guest is marked verified only when the reviewer's email matches the client
on one of the lawyer's matters. Unverified reviews are kept but clearly marked.
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user, get_optional_user
from app.core.database import get_db
from app.models.legal import FirmMember, LawyerReview, Matter
from app.models.user import User

router = APIRouter()


class ReviewBody(BaseModel):
    rating: int
    body: Optional[str] = None


class ReplyBody(BaseModel):
    reply: str


def _review_public(row: LawyerReview, author: Optional[User] = None, lawyer: Optional[User] = None) -> dict:
    return {
        "id": row.id,
        "lawyer_id": row.lawyer_id,
        "lawyer_username": lawyer.username if lawyer else "",
        "author": (author.full_name or author.username) if author else "A client",
        "author_username": author.username if author else "",
        "rating": row.rating,
        "body": row.body or "",
        "reply": row.reply or "",
        "is_verified": bool(row.is_verified),
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


@router.get("/lawyer/{username}")
async def lawyer_reviews(
    username: str,
    current_user: Optional[User] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    lawyer = (await db.execute(
        select(User).where(User.username == username, User.role == "lawyer")
    )).scalar_one_or_none()
    if lawyer is None:
        raise HTTPException(status_code=404, detail="Lawyer not found")
    rows = (await db.execute(
        select(LawyerReview, User)
        .outerjoin(User, User.id == LawyerReview.author_id)
        .where(LawyerReview.lawyer_id == lawyer.id)
        .order_by(LawyerReview.id.desc())
        .limit(100)
    )).all()
    reviews = [_review_public(row, author, lawyer) for row, author in rows]
    verified = [review for review in reviews if review["is_verified"]]
    average = round(sum(r["rating"] for r in reviews) / len(reviews), 2) if reviews else 0
    verified_average = round(sum(r["rating"] for r in verified) / len(verified), 2) if verified else 0
    mine = None
    if current_user is not None:
        mine_row = (await db.execute(
            select(LawyerReview).where(
                LawyerReview.lawyer_id == lawyer.id,
                LawyerReview.author_id == current_user.id,
            )
        )).scalar_one_or_none()
        if mine_row is not None:
            mine = _review_public(mine_row, current_user, lawyer)
    return {
        "reviews": reviews,
        "count": len(reviews),
        "average": average,
        "verified_average": verified_average,
        "verified_count": len(verified),
        "mine": mine,
        "can_review": bool(current_user and current_user.id != lawyer.id),
    }


@router.post("/lawyer/{username}", status_code=201)
async def submit_review(
    username: str,
    payload: ReviewBody,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    lawyer = (await db.execute(
        select(User).where(User.username == username, User.role == "lawyer")
    )).scalar_one_or_none()
    if lawyer is None:
        raise HTTPException(status_code=404, detail="Lawyer not found")
    if lawyer.id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot review your own profile")
    if payload.rating < 1 or payload.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")

    lawyer_firms = select(FirmMember.firm_id).where(
        FirmMember.user_id == lawyer.id,
        FirmMember.status == "active",
    )
    matter = (await db.execute(
        select(Matter).where(
            or_(Matter.owner_id == lawyer.id, Matter.firm_id.in_(lawyer_firms)),
            or_(
                Matter.client_user_id == current_user.id,
                func.lower(Matter.client_email) == (current_user.email or "").lower(),
            ),
        )
    )).scalars().first()
    verified = matter is not None

    existing = (await db.execute(
        select(LawyerReview).where(
            LawyerReview.lawyer_id == lawyer.id,
            LawyerReview.author_id == current_user.id,
        )
    )).scalar_one_or_none()
    if existing is not None:
        existing.rating = int(payload.rating)
        existing.body = (payload.body or "").strip()[:4000] or None
        existing.is_verified = verified or bool(existing.is_verified)
        if matter is not None:
            existing.matter_id = matter.id
        row = existing
    else:
        row = LawyerReview(
            lawyer_id=lawyer.id,
            author_id=current_user.id,
            matter_id=matter.id if matter else None,
            rating=int(payload.rating),
            body=(payload.body or "").strip()[:4000] or None,
            is_verified=verified,
        )
        db.add(row)
    await db.commit()
    await db.refresh(row)
    return {
        "review": _review_public(row, current_user, lawyer),
        "message": "Review saved" + (" and verified against your matter." if verified else "."),
    }


@router.get("/me")
async def my_reviews(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(LawyerReview, User)
        .outerjoin(User, User.id == LawyerReview.author_id)
        .where(LawyerReview.lawyer_id == current_user.id)
        .order_by(LawyerReview.id.desc())
        .limit(200)
    )).all()
    reviews = [_review_public(row, author, current_user) for row, author in rows]
    average = round(sum(r["rating"] for r in reviews) / len(reviews), 2) if reviews else 0
    return {"reviews": reviews, "average": average, "count": len(reviews)}


@router.post("/{review_id}/reply")
async def reply_to_review(
    review_id: int,
    payload: ReplyBody,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = (await db.execute(
        select(LawyerReview).where(LawyerReview.id == review_id, LawyerReview.lawyer_id == current_user.id)
    )).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Review not found")
    row.reply = (payload.reply or "").strip()[:2000] or None
    await db.commit()
    return {"review": _review_public(row, None, current_user)}
