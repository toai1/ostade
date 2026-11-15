from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.api.auth import get_current_user, user_public, user_private, split_areas
from app.api.feed import build_posts
from app.agent import jurisdiction as jur
from app.models.user import User
from app.models.social import Post, PostLike

router = APIRouter()


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    headline: Optional[str] = None
    bio: Optional[str] = None
    bar_number: Optional[str] = None
    jurisdiction: Optional[str] = None
    location: Optional[str] = None
    practice_areas: Optional[list] = None
    firm_name: Optional[str] = None
    languages: Optional[list] = None
    years_experience: Optional[int] = None
    website: Optional[str] = None


@router.get("")
async def list_lawyers(
    q: Optional[str] = None,
    jurisdiction: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # The directory lists lawyers only — guests are not part of the membership.
    stmt = select(User).where(User.role == "lawyer")
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(
            User.full_name.ilike(like),
            User.username.ilike(like),
            User.headline.ilike(like),
            User.practice_areas.ilike(like),
            User.location.ilike(like),
            User.firm_name.ilike(like),
        ))
    if jurisdiction:
        stmt = stmt.where(User.jurisdiction == jurisdiction)

    users = (await db.execute(stmt.order_by(User.created_at.asc()).limit(200))).scalars().all()

    post_rows = (await db.execute(select(Post.author_id, func.count(Post.id)).group_by(Post.author_id))).all()
    counts = {row[0]: row[1] for row in post_rows}

    lawyers = []
    for u in users:
        data = user_public(u)
        data["post_count"] = counts.get(u.id, 0)
        data["is_me"] = u.id == current_user.id
        lawyers.append(data)

    return {"lawyers": lawyers}


@router.get("/me/profile")
async def my_profile(current_user: User = Depends(get_current_user)):
    return {"lawyer": user_private(current_user)}


@router.put("/me/profile")
async def update_my_profile(payload: ProfileUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if payload.full_name is not None and payload.full_name.strip():
        current_user.full_name = payload.full_name.strip()[:255]
    if payload.headline is not None:
        current_user.headline = payload.headline.strip()[:200]
    if payload.bio is not None:
        current_user.bio = payload.bio.strip()[:2000]
    if payload.bar_number is not None:
        current_user.bar_number = payload.bar_number.strip()[:100]
    if payload.jurisdiction is not None:
        current_user.jurisdiction = payload.jurisdiction.strip()[:100]
        # Keep the assistant's default law in step with the profile.
        current_user.country = (
            jur.code_for(payload.jurisdiction) or current_user.country or jur.DEFAULT_CODE
        )
    if payload.location is not None:
        current_user.location = payload.location.strip()[:150]
    if payload.practice_areas is not None:
        current_user.practice_areas = ", ".join([a.strip() for a in payload.practice_areas if a.strip()])[:300] or None
    if payload.firm_name is not None:
        current_user.firm_name = payload.firm_name.strip()[:200] or None
    if payload.languages is not None:
        current_user.languages = ", ".join([a.strip() for a in payload.languages if a.strip()])[:200] or None
    if payload.years_experience is not None:
        current_user.years_experience = max(0, min(int(payload.years_experience), 80))
    if payload.website is not None:
        current_user.website = payload.website.strip()[:300] or None

    await db.commit()
    await db.refresh(current_user)

    data = user_private(current_user)
    data["practice_areas"] = split_areas(current_user.practice_areas)
    data["languages"] = split_areas(current_user.languages)
    return {"message": "Profile updated", "lawyer": data}


@router.get("/{username}")
async def get_lawyer(username: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    lawyer = (await db.execute(
        select(User).where(User.username == username, User.role == "lawyer")
    )).scalar_one_or_none()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer not found")

    posts = (await db.execute(
        select(Post).where(Post.author_id == lawyer.id).order_by(Post.created_at.desc()).limit(50)
    )).scalars().all()

    likes_received = (await db.execute(
        select(func.count(PostLike.id)).join(Post, Post.id == PostLike.post_id).where(Post.author_id == lawyer.id)
    )).scalar() or 0

    profile = user_public(lawyer)
    profile["post_count"] = len(posts)
    profile["likes_received"] = likes_received
    profile["is_me"] = lawyer.id == current_user.id

    return {"lawyer": profile, "posts": await build_posts(db, posts, current_user.id)}
