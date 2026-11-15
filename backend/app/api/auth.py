from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from datetime import datetime, timedelta
import re
import jwt
import bcrypt
from typing import Optional

from app.core.database import get_db
from app.core.config import settings
from app.core.plans import TRIAL_DAYS, effective_plan, trial_active, trial_days_left
from app.models.user import User
from app.agent import jurisdiction as jur

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)

USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,39}$")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8")[:72], hashed_password.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8")[:72], bcrypt.gensalt()).decode("utf-8")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def split_areas(value: Optional[str]) -> list:
    if not value:
        return []
    return [a.strip() for a in value.replace(";", ",").split(",") if a.strip()]


def user_public(user: User) -> dict:
    """Public representation of a member. Never exposes the password hash or email."""
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name or user.username,
        "headline": user.headline or "Lawyer",
        "bio": user.bio or "",
        "role": user.role or "lawyer",
        "bar_number": user.bar_number,
        "jurisdiction": user.jurisdiction,
        "country": getattr(user, "country", None)
        or jur.code_for(user.jurisdiction)
        or jur.DEFAULT_CODE,
        "country_name": jur.country_name(
            getattr(user, "country", None) or jur.code_for(user.jurisdiction) or jur.DEFAULT_CODE
        ),
        "location": user.location,
        "practice_areas": split_areas(user.practice_areas),
        "organization": user.organization,
        "firm_name": user.firm_name,
        "languages": split_areas(user.languages),
        "years_experience": user.years_experience,
        "website": user.website,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def user_private(user: User) -> dict:
    data = user_public(user)
    data["email"] = user.email
    # Bar verification state: the UI shows "pending review" instead of letting
    # a lawyer discover it only when posting fails.
    data["is_verified"] = bool(user.is_verified)
    data["plan"] = user.plan
    data["effective_plan"] = effective_plan(user)
    data["trial_active"] = trial_active(user)
    data["trial_days_left"] = trial_days_left(user)
    data["trial_days"] = TRIAL_DAYS
    data["trial_ends_at"] = user.trial_ends_at.isoformat() if user.trial_ends_at else None
    return data


async def require_lawyer(user: User) -> User:
    """Guard for lawyer-only actions: posting, endorsing, commenting, workspace."""
    if (user.role or "lawyer") != "lawyer":
        raise HTTPException(
            status_code=403,
            detail="Guest accounts can read the feed and message lawyers, but cannot post.",
        )
    # Optional gate for a bar-supervised network: a self-declared bar number is
    # not proof of membership, so posting waits for the association's approval.
    if settings.VERIFY_LAWYERS and not getattr(user, "is_verified", False):
        raise HTTPException(
            status_code=403,
            detail="Your bar membership is still being verified. You can read the feed and message colleagues meanwhile.",
        )
    return user


async def get_current_user(token: Optional[str] = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exception
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email = payload.get("sub")
        if email is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user is None:
        raise credentials_exception
    return user


async def get_optional_user(token: Optional[str] = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)):
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email = payload.get("sub")
        if not email:
            return None
    except jwt.PyJWTError:
        return None
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


class RegisterPayload(BaseModel):
    email: str
    username: str
    password: str
    account_type: Optional[str] = "lawyer"  # lawyer | guest
    organization_type: Optional[str] = "person"  # for guests: person | company
    full_name: Optional[str] = None
    headline: Optional[str] = None
    bar_number: Optional[str] = None
    jurisdiction: Optional[str] = None
    country: Optional[str] = None  # ISO code or country name; falls back to jurisdiction
    location: Optional[str] = None
    practice_areas: Optional[list] = None
    organization: Optional[str] = None


class LoginPayload(BaseModel):
    email: str
    password: str


def normalize_username(value: str) -> str:
    slug = re.sub(r"[^a-z0-9._-]", "", (value or "").strip().lower())
    return slug[:40]


@router.post("/register")
async def register(payload: RegisterPayload, db: AsyncSession = Depends(get_db)):
    if not settings.REGISTRATION_OPEN:
        raise HTTPException(
            status_code=403,
            detail="Registration is closed. Contact the bar association to be invited.",
        )
    email = (payload.email or "").strip().lower()
    username = normalize_username(payload.username)
    is_guest = (payload.account_type or "lawyer").strip().lower() == "guest"

    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Please enter a valid email address")
    if not USERNAME_RE.match(username):
        raise HTTPException(
            status_code=400,
            detail="Username must be 3-40 characters, lowercase letters, numbers, dot, dash or underscore",
        )
    if len(payload.password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    if not is_guest:
        if not (payload.bar_number or "").strip():
            raise HTTPException(status_code=400, detail="A bar registration number is required. Ostade is for licensed lawyers only.")
        if not (payload.jurisdiction or "").strip():
            raise HTTPException(status_code=400, detail="Please select the jurisdiction you are licensed in")

    exists = await db.execute(select(User).where(User.email == email))
    if exists.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    exists = await db.execute(select(User).where(User.username == username))
    if exists.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Username already taken")

    if is_guest:
        organization = (payload.organization or "").strip()
        default_headline = organization or (
            "Company" if (payload.organization_type or "person") == "company" else "Individual"
        )
    else:
        organization = None
        default_headline = (payload.headline or "").strip() or "Lawyer"

    user = User(
        email=email,
        username=username,
        hashed_password=get_password_hash(payload.password),
        role="guest" if is_guest else "lawyer",
        full_name=(payload.full_name or "").strip() or username,
        headline=default_headline,
        bar_number=None if is_guest else (payload.bar_number or "").strip(),
        jurisdiction=None if is_guest else (payload.jurisdiction or "").strip(),
        # The assistant answers under this country's law unless the question
        # names another one. Guests pick a country later; until then Algeria.
        country=jur.code_for(payload.country)
        or jur.code_for(payload.jurisdiction)
        or jur.DEFAULT_CODE,
        location=(payload.location or "").strip() or None,
        organization=organization or None,
        practice_areas=", ".join(payload.practice_areas or []) or None,
        trial_ends_at=datetime.utcnow() + timedelta(days=TRIAL_DAYS),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    token = create_access_token(data={"sub": user.email})
    return {"access_token": token, "token_type": "bearer", "user": user_private(user)}


@router.post("/login")
async def login(payload: LoginPayload, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == (payload.email or "").strip().lower()))
    user = result.scalar_one_or_none()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive account")

    token = create_access_token(data={"sub": user.email})
    return {"access_token": token, "token_type": "bearer", "user": user_private(user)}


@router.post("/token")
async def login_form(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalar_one_or_none()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    token = create_access_token(data={"sub": user.email})
    return {"access_token": token, "token_type": "bearer", "user": user_private(user)}


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return user_private(current_user)
