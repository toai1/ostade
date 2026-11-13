from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
import os
import shutil
import aiofiles
from datetime import datetime
from typing import Optional

from app.core.config import settings
from app.core.database import get_db
from app.core.plans import effective_plan
from app.api.auth import get_current_user
from app.models.user import User

router = APIRouter()


def _resolve_within(base_dir: str, name: str) -> str:
    """Resolve an untrusted file name inside ``base_dir``.

    Route parameters are joined to a shared directory, and on Windows a
    backslash is a path separator, so ``..\\..\\data.db`` used to escape it.
    Only a bare file name is accepted and the resolved path must stay inside
    the base directory.
    """
    safe = os.path.basename((name or "").replace("\\", "/"))
    if not safe or safe in (".", ".."):
        raise HTTPException(status_code=400, detail="Invalid file name")
    root = os.path.realpath(base_dir)
    candidate = os.path.realpath(os.path.join(root, safe))
    try:
        inside = os.path.commonpath([candidate, root]) == root
    except ValueError:  # different drives on Windows
        inside = False
    if not inside:
        raise HTTPException(status_code=400, detail="Invalid file name")
    return candidate


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Check file size limit based on plan
    file_size = 0
    contents = await file.read()
    file_size = len(contents)

    plan = effective_plan(current_user)
    max_size = get_file_size_limit(plan)
    if file_size > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size for {plan} plan is {max_size // (1024*1024)}MB"
        )

    # Check daily conversion limit
    await check_daily_limit(current_user, db)

    # Save file
    timestamp = datetime.now().timestamp()
    original = os.path.basename((file.filename or "upload").replace("\\", "/")) or "upload"
    filename = f"{timestamp}_{original}"
    file_path = _resolve_within(settings.UPLOAD_DIR, filename)

    async with aiofiles.open(file_path, 'wb') as f:
        await f.write(contents)

    return {
        "filename": file.filename,
        "file_path": file_path,
        "file_size": file_size,
        "uploaded_at": datetime.now().isoformat()
    }


@router.get("/download/{filename}")
async def download_file(
    filename: str,
    current_user: User = Depends(get_current_user)
):
    file_path = _resolve_within(settings.PROCESSED_DIR, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        file_path,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.delete("/delete/{filename}")
async def delete_file(
    filename: str,
    current_user: User = Depends(get_current_user)
):
    # Try both upload and processed directories
    file_path = _resolve_within(settings.UPLOAD_DIR, filename)
    if not os.path.exists(file_path):
        file_path = _resolve_within(settings.PROCESSED_DIR, filename)
    
    if os.path.exists(file_path):
        os.remove(file_path)
        return {"message": "File deleted successfully"}
    
    raise HTTPException(status_code=404, detail="File not found")


@router.get("/list")
async def list_files(
    current_user: User = Depends(get_current_user),
    directory: str = "processed"
):
    if directory == "uploaded":
        base_dir = settings.UPLOAD_DIR
    else:
        base_dir = settings.PROCESSED_DIR

    files = []
    if os.path.exists(base_dir):
        for filename in os.listdir(base_dir):
            file_path = os.path.join(base_dir, filename)
            if os.path.isfile(file_path):
                files.append({
                    "filename": filename,
                    "size": os.path.getsize(file_path),
                    "created": datetime.fromtimestamp(os.path.getctime(file_path)).isoformat()
                })

    return {"files": files}


def get_file_size_limit(plan: str) -> int:
    limits = {
        "free": 10 * 1024 * 1024,      # 10MB
        "trial": 500 * 1024 * 1024,   # 500MB
        "basic": 100 * 1024 * 1024,   # 100MB
        "pro": 2 * 1024 * 1024 * 1024,          # 2GB
        "enterprise": 15 * 1024 * 1024 * 1024   # 15GB
    }
    return limits.get(plan, 10 * 1024 * 1024)


async def check_daily_limit(user: User, db: AsyncSession):
    from sqlalchemy import select
    from datetime import datetime, date

    today = date.today()
    
    # Reset daily count if new day
    if user.daily_conversion_date is None or user.daily_conversion_date.date() != today:
        user.daily_conversions = 0
        user.daily_conversion_date = datetime.now()
        await db.commit()

    # Check limit based on the plan that applies right now (trial unlocks Pro).
    plan = effective_plan(user)
    daily_limit = get_daily_limit(plan)

    if user.daily_conversions >= daily_limit:
        raise HTTPException(
            status_code=429,
            detail=f"Daily limit reached. Upgrade to {get_next_plan(plan)} for more conversions."
        )

    # Increment count
    user.daily_conversions += 1
    await db.commit()


def get_daily_limit(plan: str) -> int:
    limits = {
        "free": 5,
        "trial": 999999,
        "basic": 50,
        "pro": 999999,
        "enterprise": 999999
    }
    return limits.get(plan, 5)


def get_next_plan(plan: str) -> str:
    next_plans = {
        "free": "Trial",
        "trial": "Basic",
        "basic": "Pro",
        "pro": "Enterprise"
    }
    return next_plans.get(plan, "Pro")