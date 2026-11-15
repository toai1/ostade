from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.api.auth import get_current_user, user_private
from app.agent import jurisdiction as jur
from app.models.user import User

router = APIRouter()


class ProfilePayload(BaseModel):
    full_name: Optional[str] = None
    headline: Optional[str] = None
    bio: Optional[str] = None
    bar_number: Optional[str] = None
    jurisdiction: Optional[str] = None
    location: Optional[str] = None
    practice_areas: Optional[list] = None


@router.get("/profile")
async def get_profile(current_user: User = Depends(get_current_user)):
    return user_private(current_user)


@router.put("/profile")
async def update_profile(
    payload: ProfilePayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if payload.full_name:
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

    await db.commit()
    await db.refresh(current_user)
    return {"message": "Profile updated", "lawyer": user_private(current_user)}


@router.get("/usage")
async def get_usage(current_user: User = Depends(get_current_user)):
    return {
        "daily_conversions": current_user.daily_conversions,
        "ocr_pages_month": current_user.ocr_pages_month,
        "plan": current_user.plan,
    }
