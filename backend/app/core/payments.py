"""Chargily checkout and webhook helpers.

Chargily is the practical online card/CIB/Edahabia gateway for Algerian
businesses. The integration is optional: without ``CHARGILY_SECRET`` the API
reports ``configured: false`` and the UI keeps the manual payment flow.

The webhook is the only place a payment is trusted. It verifies the HMAC of the
raw request body with ``CHARGILY_WEBHOOK_SECRET`` before changing any plan or
invoice.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from typing import Optional

import httpx

from app.core.config import settings


def configured() -> bool:
    return bool((getattr(settings, "CHARGILY_SECRET", "") or "").strip())


def _api_base() -> str:
    mode = (getattr(settings, "CHARGILY_MODE", "test") or "test").strip().lower()
    if mode == "live":
        return "https://pay.chargily.net/api/v2"
    return "https://pay.chargily.net/test/api/v2"


async def create_checkout(
    *,
    amount: int,
    description: str,
    success_url: str,
    metadata: dict,
    failure_url: Optional[str] = None,
    webhook_endpoint: Optional[str] = None,
) -> dict:
    if not configured():
        raise RuntimeError("Online checkout is not configured")
    if amount < 75:
        # Chargily's minimum charge is 75 DZD.
        amount = 75
    payload = {
        "amount": int(amount),
        "currency": "dzd",
        "success_url": success_url,
        "description": description[:255],
        "metadata": metadata,
    }
    if failure_url:
        payload["failure_url"] = failure_url
    if webhook_endpoint:
        payload["webhook_endpoint"] = webhook_endpoint
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"{_api_base()}/checkouts",
            headers={
                "Authorization": f"Bearer {settings.CHARGILY_SECRET.strip()}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
    if response.status_code >= 400:
        raise RuntimeError(f"Chargily {response.status_code}: {response.text[:300]}")
    data = response.json()
    return {
        "id": data.get("id"),
        "checkout_url": data.get("checkout_url"),
        "status": data.get("status"),
        "amount": data.get("amount"),
        "currency": data.get("currency") or "DZD",
    }


async def get_checkout(checkout_id: str) -> dict:
    if not configured():
        raise RuntimeError("Online checkout is not configured")
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(
            f"{_api_base()}/checkouts/{checkout_id}",
            headers={"Authorization": f"Bearer {settings.CHARGILY_SECRET.strip()}"},
        )
    if response.status_code >= 400:
        raise RuntimeError(f"Chargily {response.status_code}: {response.text[:300]}")
    return response.json()


def verify_webhook(raw_body: bytes, signature: Optional[str]) -> bool:
    secret = (getattr(settings, "CHARGILY_WEBHOOK_SECRET", "") or "").strip()
    if not secret or not signature:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


def parse_event(raw_body: bytes) -> dict:
    try:
        data = json.loads(raw_body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}
