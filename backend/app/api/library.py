"""Per-lawyer local file library used by the FileManager module.

Files are written to the local data directory (never uploaded to a server in
desktop mode) inside a folder scoped to the owning lawyer, and every read or
delete is checked against the current user.
"""
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import os
import re
from datetime import datetime
from typing import Optional

from app.core.config import settings
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.models.social import FileAsset

router = APIRouter()

MAX_LIBRARY_BYTES = 500 * 1024 * 1024


def library_dir(user_id: int) -> str:
    path = os.path.join(settings.PROCESSED_DIR, "library", str(user_id))
    os.makedirs(path, exist_ok=True)
    return path


def safe_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", name or "file")
    cleaned = cleaned.lstrip(".")
    return cleaned[-120:] or "file"


def asset_public(asset: FileAsset) -> dict:
    return {
        "id": asset.id,
        "filename": asset.filename,
        "tool": asset.tool,
        "size": asset.size,
        "created_at": asset.created_at.isoformat() if asset.created_at else None,
    }


@router.post("/upload")
async def upload_to_library(
    file: UploadFile = File(...),
    tool: str = Form("document"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(contents) > MAX_LIBRARY_BYTES:
        raise HTTPException(status_code=413, detail="File is larger than the 500MB local limit")

    original = safe_name(file.filename or "file")
    stored = f"{int(datetime.now().timestamp() * 1000)}_{original}"
    path = os.path.join(library_dir(current_user.id), stored)

    with open(path, "wb") as f:
        f.write(contents)

    asset = FileAsset(
        user_id=current_user.id,
        filename=original,
        stored_path=path,
        tool=(tool or "document")[:80],
        size=len(contents),
    )
    db.add(asset)
    await db.commit()
    await db.refresh(asset)

    return {"asset": asset_public(asset)}


@router.get("")
async def list_library(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    assets = (await db.execute(
        select(FileAsset).where(FileAsset.user_id == current_user.id).order_by(FileAsset.created_at.desc())
    )).scalars().all()

    alive = [a for a in assets if os.path.exists(a.stored_path)]
    total = sum(a.size for a in alive)
    return {"files": [asset_public(a) for a in alive], "total_size": total, "storage_dir": library_dir(current_user.id)}


@router.get("/{asset_id}/download")
async def download_asset(asset_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    asset = (await db.execute(
        select(FileAsset).where(FileAsset.id == asset_id, FileAsset.user_id == current_user.id)
    )).scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail="File not found")
    if not os.path.exists(asset.stored_path):
        raise HTTPException(status_code=410, detail="File no longer exists on this device")

    return FileResponse(
        asset.stored_path,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{asset.filename}"'},
    )


@router.delete("/{asset_id}")
async def delete_asset(asset_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    asset = (await db.execute(
        select(FileAsset).where(FileAsset.id == asset_id, FileAsset.user_id == current_user.id)
    )).scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail="File not found")

    try:
        if os.path.exists(asset.stored_path):
            os.remove(asset.stored_path)
    except OSError:
        pass

    await db.delete(asset)
    await db.commit()
    return {"message": "File deleted from this device"}
