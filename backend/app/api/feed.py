from fastapi import APIRouter, Depends, HTTPException, File, Form, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List
import os
import re
import secrets

from app.core.database import get_db
from app.core.config import settings
from app.api.auth import get_current_user, user_public, require_lawyer
from app.models.user import User
from app.models.social import Post, PostLike, Comment, PostAttachment

router = APIRouter()

CATEGORIES = ["Legal update", "Case law", "Contract", "Court practice", "Question", "Opinion", "Firm news"]

MAX_ATTACHMENTS = 10
MAX_ATTACHMENT_BYTES = 25 * 1024 * 1024
IMAGE_MIMES = {"image/jpeg", "image/png", "image/webp", "image/gif", "image/bmp", "image/tiff"}


class PostPayload(BaseModel):
    body: str
    title: Optional[str] = None
    category: Optional[str] = "Legal update"


class CommentPayload(BaseModel):
    body: str


def posts_dir(post_id: int) -> str:
    path = os.path.join(settings.PROCESSED_DIR, "posts", str(post_id))
    os.makedirs(path, exist_ok=True)
    return path


def clean_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", name or "attachment").lstrip(".")
    return cleaned[-140:] or "attachment"


def unique_filename(name: str) -> str:
    return f"{secrets.token_hex(4)}-{clean_filename(name)}"


def attachment_public(att: PostAttachment) -> dict:
    kind = "file"
    if (att.mime or "").startswith("image/"):
        kind = "image"
    elif att.mime == "application/pdf":
        kind = "pdf"
    return {
        "id": att.id,
        "filename": att.filename,
        "mime": att.mime,
        "size": att.size,
        "kind": kind,
        "url": f"/api/feed/attachments/{att.id}",
    }


def post_public(post, author, like_count, liked, comment_count, attachments=None) -> dict:
    return {
        "id": post.id,
        "title": post.title,
        "body": post.body,
        "category": post.category or "Legal update",
        "created_at": post.created_at.isoformat() if post.created_at else None,
        "like_count": like_count,
        "comment_count": comment_count,
        "liked": liked,
        "author": user_public(author) if author else None,
        "attachments": attachments or [],
    }


async def build_posts(db: AsyncSession, posts: list, viewer_id: Optional[int]) -> list:
    if not posts:
        return []
    post_ids = [p.id for p in posts]
    author_ids = {p.author_id for p in posts}

    authors = {u.id: u for u in (await db.execute(select(User).where(User.id.in_(author_ids)))).scalars()}
    like_rows = (await db.execute(
        select(PostLike.post_id, func.count(PostLike.id)).where(PostLike.post_id.in_(post_ids)).group_by(PostLike.post_id)
    )).all()
    likes = {row[0]: row[1] for row in like_rows}
    comment_rows = (await db.execute(
        select(Comment.post_id, func.count(Comment.id)).where(Comment.post_id.in_(post_ids)).group_by(Comment.post_id)
    )).all()
    comments = {row[0]: row[1] for row in comment_rows}

    liked_ids = set()
    if viewer_id:
        liked_ids = {pl.post_id for pl in (await db.execute(
            select(PostLike).where(PostLike.post_id.in_(post_ids), PostLike.user_id == viewer_id)
        )).scalars()}

    attachment_rows = (await db.execute(
        select(PostAttachment).where(PostAttachment.post_id.in_(post_ids)).order_by(PostAttachment.id.asc())
    )).scalars().all()
    attachments = {}
    for att in attachment_rows:
        attachments.setdefault(att.post_id, []).append(attachment_public(att))

    return [
        post_public(p, authors.get(p.author_id), likes.get(p.id, 0), p.id in liked_ids, comments.get(p.id, 0),
                    attachments.get(p.id, []))
        for p in posts
    ]


@router.get("/categories")
async def categories():
    return {"categories": CATEGORIES}


@router.get("")
async def list_feed(
    category: Optional[str] = None,
    q: Optional[str] = None,
    username: Optional[str] = None,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Post)
    if category and category != "All":
        stmt = stmt.where(Post.category == category)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where((Post.body.ilike(like)) | (Post.title.ilike(like)))
    if username:
        author = (await db.execute(select(User).where(User.username == username))).scalar_one_or_none()
        if not author:
            raise HTTPException(status_code=404, detail="Lawyer not found")
        stmt = stmt.where(Post.author_id == author.id)

    stmt = stmt.order_by(Post.created_at.desc(), Post.id.desc()).limit(max(1, min(limit, 100)))
    posts = (await db.execute(stmt)).scalars().all()
    return {"posts": await build_posts(db, posts, current_user.id)}


@router.post("")
async def create_post(
    title: str = Form(""),
    body: str = Form(...),
    category: str = Form("Legal update"),
    attachments: List[UploadFile] = File(default=[]),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    body = (body or "").strip()
    if len(body) < 10:
        raise HTTPException(status_code=400, detail="A legal post needs at least 10 characters")
    if len(body) > 10000:
        raise HTTPException(status_code=400, detail="Post is too long (max 10,000 characters)")
    if len(attachments) > MAX_ATTACHMENTS:
        raise HTTPException(status_code=400, detail=f"A post can carry at most {MAX_ATTACHMENTS} attachments")

    post = Post(
        author_id=current_user.id,
        title=(title or "").strip() or None,
        body=body,
        category=category if category in CATEGORIES else "Legal update",
    )
    db.add(post)
    await db.commit()
    await db.refresh(post)

    saved = []
    for upload in attachments or []:
        contents = await upload.read()
        if not contents:
            continue
        if len(contents) > MAX_ATTACHMENT_BYTES:
            raise HTTPException(status_code=413, detail=f"{upload.filename} is larger than the 25MB attachment limit")
        name = clean_filename(upload.filename)
        path = os.path.join(posts_dir(post.id), unique_filename(name))
        with open(path, "wb") as handle:
            handle.write(contents)
        saved.append(PostAttachment(
            post_id=post.id,
            author_id=current_user.id,
            filename=name,
            stored_path=path,
            mime=upload.content_type or "application/octet-stream",
            size=len(contents),
        ))
    if saved:
        db.add_all(saved)
        await db.commit()

    return {"post": post_public(
        post, current_user, 0, False, 0,
        [attachment_public(a) for a in saved],
    )}


@router.delete("/{post_id}")
async def delete_post(post_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    post = (await db.execute(select(Post).where(Post.id == post_id))).scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.author_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only delete your own posts")

    for att in (await db.execute(select(PostAttachment).where(PostAttachment.post_id == post_id))).scalars():
        try:
            if att.stored_path and os.path.isfile(att.stored_path):
                os.remove(att.stored_path)
        except OSError:
            pass
    await db.execute(Comment.__table__.delete().where(Comment.post_id == post_id))
    await db.execute(PostLike.__table__.delete().where(PostLike.post_id == post_id))
    await db.delete(post)
    await db.commit()
    return {"message": "Post deleted"}


@router.post("/{post_id}/like")
async def toggle_like(post_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await require_lawyer(current_user)
    post = (await db.execute(select(Post).where(Post.id == post_id))).scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    existing = (await db.execute(
        select(PostLike).where(PostLike.post_id == post_id, PostLike.user_id == current_user.id)
    )).scalar_one_or_none()

    if existing:
        await db.delete(existing)
        liked = False
    else:
        db.add(PostLike(post_id=post_id, user_id=current_user.id))
        liked = True
    await db.commit()

    count = (await db.execute(select(func.count(PostLike.id)).where(PostLike.post_id == post_id))).scalar() or 0
    return {"liked": liked, "like_count": count}


@router.get("/{post_id}/comments")
async def list_comments(post_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(Comment).where(Comment.post_id == post_id).order_by(Comment.created_at.asc())
    )).scalars().all()
    author_ids = {c.author_id for c in rows}
    authors = {u.id: u for u in (await db.execute(select(User).where(User.id.in_(author_ids)))).scalars()} if author_ids else {}

    return {"comments": [{
        "id": c.id,
        "body": c.body,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "author": user_public(authors[c.author_id]) if authors.get(c.author_id) else None,
    } for c in rows]}


@router.post("/{post_id}/comments")
async def add_comment(post_id: int, payload: CommentPayload, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await require_lawyer(current_user)
    post = (await db.execute(select(Post).where(Post.id == post_id))).scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    body = (payload.body or "").strip()
    if not body:
        raise HTTPException(status_code=400, detail="Comment cannot be empty")

    comment = Comment(post_id=post_id, author_id=current_user.id, body=body[:2000])
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    return {"comment": {
        "id": comment.id,
        "body": comment.body,
        "created_at": comment.created_at.isoformat() if comment.created_at else None,
        "author": user_public(current_user),
    }}


@router.get("/attachments/{attachment_id}")
async def download_attachment(attachment_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    att = (await db.execute(select(PostAttachment).where(PostAttachment.id == attachment_id))).scalar_one_or_none()
    if not att or not att.stored_path or not os.path.isfile(att.stored_path):
        raise HTTPException(status_code=404, detail="Attachment not found")
    return FileResponse(att.stored_path, media_type=att.mime or "application/octet-stream", filename=att.filename)
