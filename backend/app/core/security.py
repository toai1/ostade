"""Hardening shared by every deployment target.

Pure-ASGI middleware is used on purpose: the assistant streams answers as
Server-Sent Events, and request/response wrapping middleware can delay or
buffer that stream. These classes only inspect the scope and the response
start message, so streaming stays untouched.

Rate limiting is deliberately in-process. One API instance is the deployment
target; if Ostade is ever scaled to several workers, move the bucket to Redis.
"""

from __future__ import annotations

import time
from collections import deque
from typing import Deque, Dict, Tuple

from starlette.datastructures import MutableHeaders
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.config import settings

# Endpoints that hand out or create credentials.
AUTH_PATHS = frozenset({
    "/api/auth/login",
    "/api/auth/token",
    "/api/auth/register",
})


def client_ip(request: Request) -> str:
    """Best-effort client address, honouring a proxy only when configured."""
    if settings.TRUST_PROXY_HEADERS:
        forwarded = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
        if forwarded:
            return forwarded
    return request.client.host if request.client else "unknown"


class AuthRateLimitMiddleware:
    """Per-IP sliding window over credential endpoints.

    Without this, a hosted instance can be password-sprayed or signed up to
    thousands of times a minute; the desktop app never sees remote traffic.
    """

    def __init__(self, app, limit: int | None = None, window_seconds: int = 60):
        self.app = app
        self.limit = limit or max(1, settings.AUTH_RATE_LIMIT_PER_MINUTE)
        self.window = window_seconds
        self.buckets: Dict[Tuple[str, str], Deque[float]] = {}

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)

        request = Request(scope)
        path = request.url.path.rstrip("/")
        if request.method != "OPTIONS" and path in AUTH_PATHS:
            key = (client_ip(request), path)
            now = time.monotonic()
            hits = self.buckets.setdefault(key, deque())
            while hits and now - hits[0] > self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                retry_after = max(1, int(self.window - (now - hits[0])))
                response = JSONResponse(
                    {"detail": "Too many attempts. Please wait a minute and try again."},
                    status_code=429,
                    headers={"Retry-After": str(retry_after)},
                )
                return await response(scope, receive, send)
            hits.append(now)
            if len(self.buckets) > 4096:  # bound memory under hostile traffic
                for stale in [k for k, v in self.buckets.items() if not v][:1024]:
                    self.buckets.pop(stale, None)

        await self.app(scope, receive, send)


class SecurityHeadersMiddleware:
    """Adds the small set of headers a public Ostade install should always send."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.setdefault("X-Content-Type-Options", "nosniff")
                headers.setdefault("Referrer-Policy", "no-referrer")
                headers.setdefault("X-Frame-Options", "DENY")
                if (settings.PUBLIC_ORIGIN or "").startswith("https://"):
                    headers.setdefault(
                        "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
                    )
            await send(message)

        await self.app(scope, receive, send_with_headers)


def is_admin(user) -> bool:
    """Administrators are configured by email, never by database row id.

    The previous ``user.id == 1`` shortcut handed permanent Pro access and the
    billing console to whoever happened to register first.
    """
    email = (getattr(user, "email", "") or "").strip().lower()
    return bool(email) and email in settings.admin_emails()
