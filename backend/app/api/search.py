"""One search box across the whole platform.

The point is that a lawyer should never have to remember which module holds a
name. Results are grouped and every group is scoped to what the member may see.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user
from app.core.database import get_db
from app.core.practice import visible_matter_stmt
from app.models.legal import ClientIntake, Invoice, Matter, MatterDocument
from app.models.social import Post
from app.models.user import User

router = APIRouter()


@router.get("")
async def search(
    q: str = Query(..., min_length=2, max_length=120),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    needle = f"%{q.strip()}%"

    lawyers = (await db.execute(
        select(User).where(
            User.role == "lawyer",
            User.is_active.is_(True),
            or_(
                User.full_name.ilike(needle),
                User.username.ilike(needle),
                User.headline.ilike(needle),
                User.practice_areas.ilike(needle),
                User.location.ilike(needle),
                User.firm_name.ilike(needle),
            ),
        ).limit(8)
    )).scalars().all()

    posts = (await db.execute(
        select(Post, User)
        .join(User, User.id == Post.author_id)
        .where(or_(Post.title.ilike(needle), Post.body.ilike(needle), Post.category.ilike(needle)))
        .order_by(Post.id.desc())
        .limit(8)
    )).all()

    matter_rows = (await db.execute(
        (await visible_matter_stmt(db, current_user)).where(or_(
            Matter.title.ilike(needle),
            Matter.reference.ilike(needle),
            Matter.client_name.ilike(needle),
            Matter.client_company.ilike(needle),
            Matter.opposing_party.ilike(needle),
            Matter.case_number.ilike(needle),
            Matter.court.ilike(needle),
        )).order_by(Matter.updated_at.desc()).limit(10)
    )).scalars().all()
    matter_ids = [row.id for row in matter_rows]

    visible_ids = (await db.execute(
        (await visible_matter_stmt(db, current_user)).with_only_columns(Matter.id).limit(1000)
    )).scalars().all()

    documents = []
    if visible_ids:
        documents = (await db.execute(
            select(MatterDocument, Matter)
            .join(Matter, Matter.id == MatterDocument.matter_id)
            .where(
                MatterDocument.matter_id.in_(visible_ids),
                or_(MatterDocument.filename.ilike(needle), MatterDocument.note.ilike(needle)),
            )
            .order_by(MatterDocument.id.desc())
            .limit(8)
        )).all()

    invoices = (await db.execute(
        select(Invoice).where(
            or_(Invoice.number.ilike(needle), Invoice.client_name.ilike(needle), Invoice.client_email.ilike(needle)),
            Invoice.user_id == current_user.id,
        ).order_by(Invoice.id.desc()).limit(6)
    )).scalars().all()

    intakes = []
    if (current_user.role or "lawyer") == "lawyer":
        intakes = (await db.execute(
            select(ClientIntake).where(
                ClientIntake.lawyer_id == current_user.id,
                or_(
                    ClientIntake.name.ilike(needle),
                    ClientIntake.subject.ilike(needle),
                    ClientIntake.email.ilike(needle),
                    ClientIntake.company.ilike(needle),
                ),
            ).order_by(ClientIntake.id.desc()).limit(6)
        )).scalars().all()

    total = (
        len(lawyers) + len(posts) + len(matter_rows) + len(documents)
        + len(invoices) + len(intakes)
    )
    return {
        "query": q.strip(),
        "total": total,
        "lawyers": [
            {
                "username": row.username,
                "full_name": row.full_name or row.username,
                "headline": row.headline or "Lawyer",
                "location": row.location or "",
                "firm_name": row.firm_name or "",
                "practice_areas": row.practice_areas or "",
                "is_verified": bool(row.is_verified),
            }
            for row in lawyers
        ],
        "posts": [
            {
                "id": post.id,
                "title": post.title or "",
                "excerpt": (post.body or "")[:180],
                "author": author.full_name or author.username,
                "author_username": author.username,
                "created_at": post.created_at.isoformat() if post.created_at else None,
            }
            for post, author in posts
        ],
        "matters": [
            {
                "id": row.id,
                "title": row.title,
                "reference": row.reference or "",
                "status": row.status,
                "client_name": row.client_name or "",
                "court": row.court or "",
                "case_number": row.case_number or "",
            }
            for row in matter_rows
        ],
        "documents": [
            {
                "id": document.id,
                "matter_id": matter.id,
                "matter_title": matter.title,
                "filename": document.filename,
                "kind": document.kind,
                "created_at": document.created_at.isoformat() if document.created_at else None,
            }
            for document, matter in documents
        ],
        "invoices": [
            {
                "id": row.id,
                "number": row.number,
                "client_name": row.client_name or "",
                "status": row.status,
                "total": row.total,
                "currency": row.currency,
                "matter_id": row.matter_id,
            }
            for row in invoices
        ],
        "intakes": [
            {
                "id": row.id,
                "name": row.name,
                "subject": row.subject,
                "status": row.status,
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in intakes
        ],
    }
