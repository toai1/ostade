"""Public link helpers.

Desktop installs serve the UI from loopback, hosted installs from a real
domain. Portal, intake and signature links must use whichever origin the
visitor actually reached, unless the operator pins one.
"""
from __future__ import annotations

from fastapi import Request

from app.core.config import settings


def base_url(request: Request) -> str:
    configured = (getattr(settings, "WEB_BASE_URL", "") or settings.PUBLIC_ORIGIN or "").strip()
    if configured:
        return configured.rstrip("/")
    try:
        return str(request.base_url).rstrip("/")
    except Exception:
        return ""


def public_link(request: Request, path: str, token: str, key: str = "t") -> str:
    base = base_url(request)
    separator = "&" if "?" in path else "?"
    return f"{base}{path}{separator}{key}={token}"
