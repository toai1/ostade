"""Append-only audit trail.

Firm buyers ask two questions before they trust a practice system: who changed
this file, and when. Every mutating endpoint writes one row here. Audit writes
never break the caller: a failure is swallowed after being printed.
"""
from __future__ import annotations

from typing import Any, Optional

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.legal import AuditLog


def request_ip(request: Optional[Request]) -> Optional[str]:
    if request is None:
        return None
    forwarded = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
    if forwarded:
        return forwarded[:80]
    return (request.client.host if request.client else None) or None


async def log_audit(
    db: AsyncSession,
    user=None,
    action: str = "",
    entity: str = "",
    entity_id: Optional[int] = None,
    detail: Optional[dict[str, Any]] = None,
    request: Optional[Request] = None,
) -> None:
    """Add an audit row to the current transaction. The caller commits."""
    try:
        row = AuditLog(
            user_id=getattr(user, "id", None),
            actor_email=(getattr(user, "email", None) or "system")[:255],
            action=(action or "unknown")[:80],
            entity=(entity or "")[:60] or None,
            entity_id=entity_id,
            detail=detail or {},
            ip=request_ip(request),
        )
        db.add(row)
    except Exception as exc:  # pragma: no cover - defensive
        print(f"Audit write skipped: {exc}")
