"""HTTP surface for Ostade, the grounded Algerian-law assistant."""

import asyncio
import ipaddress
import json
import mimetypes
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.engine import (
    answer_question,
    analyze_document,
    extract_document,
    probe_provider,
)
from app.agent import citations as citation_engine
from app.agent import corpus_search
from app.agent import guides as guide_catalog
from app.agent import jurisdiction as jur
from app.agent import legal_refs
from app.agent import member_sources
from app.agent.knowledge import DISCLAIMER, ENTRIES, JORADP
from app.agent.providers import (
    PROVIDERS,
    catalog,
    normalize_provider,
    provider_for_key,
    resolve_provider,
)
from app.agent import research as research_engine
from app.agent import sources as source_catalog
from app.agent.speech import (
    guess_language,
    speech_available,
    synthesize_speech,
    transcribe_audio,
)
from app.api.auth import get_current_user
from app.api.files import get_file_size_limit
from app.core.config import settings
from app.core.database import get_db
from app.core.security import is_admin
from app.core.plans import effective_plan
from app.models.agent_settings import AgentSettings
from app.models.user import User

router = APIRouter()

MAX_ANALYSIS_BYTES = 60 * 1024 * 1024  # never load huge media into memory
# Members paste lists of links or the text of a law into the chat. 4,000
# characters was small enough that a normal source list failed validation, so
# the assistant never saw the material. The engine trims what it sends to the
# model; this limit only bounds the request body.
MAX_MESSAGE_CHARS = 30_000
# Some vendors (notably Groq behind Cloudflare) reject script-like clients.
_MODELS_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Ostade/1.1"
)

SAMPLE_QUESTIONS = {
    "ar": [
        "ما هي إجراءات الطلاق في الجزائر؟",
        "طردوني من العمل دون إشعار، ما حقوقي؟",
        "لدي شيك بدون رصيد، ما الخطوات؟",
        "كيف أُسجّل شركة SARL؟",
    ],
    "fr": [
        "Quelle est la procédure de divorce en Algérie ?",
        "J'ai été licencié sans préavis, quels sont mes droits ?",
        "J'ai reçu un chèque sans provision, que faire ?",
        "Comment créer une SARL en Algérie ?",
    ],
    "en": [
        "What is the divorce procedure in Algeria?",
        "I was fired without notice, what are my rights?",
        "I received a bounced cheque, what should I do?",
        "How do I register an SARL in Algeria?",
    ],
}


class ChatPayload(BaseModel):
    message: str = Field(..., min_length=1, max_length=MAX_MESSAGE_CHARS)
    language: Optional[str] = None
    history: Optional[List[Dict[str, str]]] = None
    mode: Optional[str] = None
    # Voice turns set this so the first words arrive immediately: the pipeline
    # reuses saved web results and never waits on a network lookup.
    fast: Optional[bool] = False
    # Optional per-request jurisdiction (ISO code or country name). The profile
    # value is used when this is empty, and a country named in the message
    # always wins over both.
    country: Optional[str] = None


class ResearchPayload(BaseModel):
    question: str = Field(..., min_length=3, max_length=MAX_MESSAGE_CHARS)
    language: Optional[str] = None
    country: Optional[str] = None


class CitationsPayload(BaseModel):
    text: str = Field(..., min_length=1, max_length=MAX_MESSAGE_CHARS)
    language: Optional[str] = None


class AnalyzePayload(BaseModel):
    text: str = Field(..., min_length=1)
    filename: Optional[str] = "pasted-text.txt"
    language: Optional[str] = None


class SpeechPayload(BaseModel):
    text: str = Field(..., min_length=1, max_length=4000)
    language: Optional[str] = None


class AgentConfigPayload(BaseModel):
    provider: str = Field(..., min_length=1, max_length=40)
    # ``None`` keeps the stored key, "" clears it, any other value replaces it.
    api_key: Optional[str] = Field(default=None, max_length=500)
    base_url: Optional[str] = Field(default=None, max_length=500)
    model: Optional[str] = Field(default=None, max_length=200)


class AgentProbePayload(BaseModel):
    """A provider/key/model combination to test without saving it first."""

    provider: str = Field(..., min_length=1, max_length=40)
    api_key: Optional[str] = Field(default=None, max_length=500)
    base_url: Optional[str] = Field(default=None, max_length=500)
    model: Optional[str] = Field(default=None, max_length=200)


async def _load_agent_row(db: AsyncSession, user: User) -> Optional[AgentSettings]:
    result = await db.execute(select(AgentSettings).where(AgentSettings.user_id == user.id))
    return result.scalar_one_or_none()


def _load_keys(row: Optional[AgentSettings]) -> Dict[str, str]:
    if row is None:
        return {}
    try:
        data = json.loads(row.keys_json or "{}")
    except (TypeError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(k): str(v) for k, v in data.items() if v}


def _agent_override(row: Optional[AgentSettings]) -> Optional[Dict[str, Any]]:
    if row is None or not (row.provider or "").strip():
        return None
    keys = _load_keys(row)
    return {
        "provider": row.provider or "",
        "api_key": keys.get((row.provider or "").strip().lower(), ""),
        "base_url": row.base_url or "",
        "model": row.model or "",
    }


def _probe_override(
    row: Optional[AgentSettings], payload: AgentProbePayload
) -> Dict[str, Any]:
    """Build a provider override from a test request plus any saved values."""
    provider = normalize_provider(payload.provider)
    keys = _load_keys(row)
    if payload.api_key is not None:
        api_key = payload.api_key.strip()
    else:
        api_key = str(keys.get(provider) or "")
    same = bool(row) and normalize_provider(row.provider or "") == provider
    saved_base = (row.base_url or "") if same and row else ""
    saved_model = (row.model or "") if same and row else ""
    return {
        "provider": provider,
        "api_key": api_key,
        "base_url": (
            payload.base_url.strip()
            if payload.base_url is not None
            else saved_base
        ),
        "model": (
            payload.model.strip()
            if payload.model is not None
            else saved_model
        ),
    }


def _mask_key(key: str) -> str:
    key = (key or "").strip()
    if not key:
        return ""
    if len(key) <= 8:
        return "•" * len(key)
    return f"{key[:4]}…{key[-4:]}"


def _settings_snapshot(row: Optional[AgentSettings]) -> Dict[str, Any]:
    override = _agent_override(row)
    config = resolve_provider(override)
    saved = bool(row is not None and (row.provider or "").strip())
    saved_key = str((override or {}).get("api_key") or "")
    saved_keys = _load_keys(row)
    return {
        "provider": config.provider,
        "label": config.label,
        "kind": config.kind,
        "model": config.model,
        "display_model": config.model_label,
        "base_url": config.base_url,
        "has_key": bool(config.api_key),
        "saved_key": bool(saved_key),
        "saved_key_providers": sorted(saved_keys),
        "using_server_key": bool(config.api_key and not saved_key),
        "key_hint": _mask_key(saved_key),
        "ready": config.ready,
        "custom": saved,
        "using_server_default": not saved,
        "requires_key": config.requires_key,
        "local": config.local,
    }


def _clean_base_url(value: str) -> str:
    value = (value or "").strip().rstrip("/")
    if not value:
        return ""
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise HTTPException(
            status_code=400,
            detail="The base URL must start with http:// or https://.",
        )
    return value


def _unlocked(user: User) -> bool:
    """Ostade is included in Pro/Enterprise, the 7-day Pro trial, and for admins."""
    return is_admin(user) or effective_plan(user) in ("pro", "enterprise")


def _profile_country(user: User) -> Optional[str]:
    """The country saved on the member's profile (chosen at registration).

    ``country`` is the canonical ISO code set at sign-up; ``jurisdiction`` is
    the label used by older rows, so it acts as a fallback.
    """
    return (
        str(getattr(user, "country", "") or "").strip()
        or str(getattr(user, "jurisdiction", "") or "").strip()
        or None
    )


def _country_for(payload: Any, user: User) -> Optional[str]:
    """Per-request country override, else the profile country."""
    explicit = str(getattr(payload, "country", "") or "").strip()
    return explicit or _profile_country(user)


def _samples_for(jurisdiction: Dict[str, Any]) -> Dict[str, List[str]]:
    """Jurisdiction-aware example questions for the assistant screen."""
    if jurisdiction.get("curated"):
        return SAMPLE_QUESTIONS
    names = {
        code: jur.country_name(jurisdiction.get("code"), code) for code in ("ar", "fr", "en")
    }

    def swap(text: str) -> str:
        return (
            text.replace("Algeria", names["en"] or "Algeria")
            .replace("Algérie", names["fr"] or "Algérie")
            .replace("الجزائر", names["ar"] or "الجزائر")
        )

    return {lang: [swap(item) for item in items] for lang, items in SAMPLE_QUESTIONS.items()}


def _sse_event(event_type: str, **fields: Any) -> str:
    """Encode one Server-Sent Event used by the streaming endpoints."""
    return "data: " + json.dumps({"type": event_type, **fields}, ensure_ascii=False) + "\n\n"


def _require_access(user: User) -> None:
    if not _unlocked(user):
        raise HTTPException(
            status_code=402,
            detail="Your free trial has ended. Ostade is included in Pro (2,000 DZD) and Enterprise (5,000 DZD).",
        )


@router.get("/info")
async def agent_info(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = await _load_agent_row(db, current_user)
    config = resolve_provider(_agent_override(row))
    jurisdiction = jur.resolve(_profile_country(current_user))
    return {
        "name": "Ostade",
        "voice_name": "Ostade",
        "focus": f"{jurisdiction['name']} law" if jurisdiction.get("name") else "Algerian law",
        "jurisdiction": jurisdiction,
        "languages": ["ar", "fr", "en"],
        "disclaimer": DISCLAIMER,
        "joradp": JORADP,
        "entries": len(ENTRIES),
        "domains": sorted({domain for entry in ENTRIES for domain in entry.get("domains", [])}),
        "sources": {
            "count": len(source_catalog.SOURCES),
            "official": sum(1 for item in source_catalog.SOURCES if item.get("official")),
            "catalog": source_catalog.catalog("fr"),
        },
        "legal_corpus": legal_refs.corpus_stats(),
        "sample_questions": _samples_for(jurisdiction),
        "capabilities": [
            "legal_qa",
            "document_analysis",
            "image_ocr",
            "schedule_actions",
            "navigation",
            "speech_to_text",
            "text_to_speech",
            "conversation_memory",
            "deep_research",
            "citation_verification",
            "full_legal_corpus",
            "article_search",
            "document_templates",
            "procedure_guides",
            "local_reasoning",
            "bring_your_own_key",
        ],
        "local_model": config.local,
        "provider": config.provider,
        "provider_label": config.label,
        "llm": {
            "enabled": config.ready,
            "model": config.model,
            "model_label": config.model_label,
            "provider": config.provider,
            "kind": config.kind,
        },
        "speech": {"stt": speech_available(), "tts": True},
        "plan": effective_plan(current_user),
        "locked": not _unlocked(current_user),
        "limits": {
            "max_message_chars": MAX_MESSAGE_CHARS,
            "max_analysis_mb": min(
                MAX_ANALYSIS_BYTES // (1024 * 1024),
                get_file_size_limit(effective_plan(current_user)) // (1024 * 1024),
            ),
        },
    }


@router.get("/sources")
async def agent_sources(
    lang: str = "",
    current_user: User = Depends(get_current_user),
):
    """The official and reference sites used by Ostade research."""
    code = (lang or "").strip().lower()[:2]
    if code not in ("ar", "fr", "en"):
        code = "fr"
    items = source_catalog.catalog(code)
    return {
        "count": len(items),
        "official": sum(1 for item in items if item.get("official")),
        "sources": items,
        "joradp": JORADP,
    }


def _catalog_lang(lang: str = "") -> str:
    code = (lang or "").strip().lower()[:2]
    return code if code in ("ar", "fr", "en") else "fr"


@router.post("/verify-citations")
async def verify_citations(
    payload: CitationsPayload,
    current_user: User = Depends(get_current_user),
):
    """Check each statutory reference in a pasted judgment or contract.

    Articles that cannot be matched to a bundled legal text are reported as
    unverified; their existence is never denied.
    """
    lang = _catalog_lang(payload.language or "")
    report = await citation_engine.verify(payload.text, lang)
    if not report:
        return {
            "language": lang,
            "count": 0,
            "items": [],
            "answer": "",
            "engine": "citations",
        }
    result = dict(report)
    result.update(citation_engine.compose(report, lang))
    result["language"] = lang
    return result


@router.get("/templates")
async def agent_templates(
    lang: str = "",
    current_user: User = Depends(get_current_user),
):
    """Fill-in legal documents whose clauses carry a verified legal basis."""
    code = _catalog_lang(lang)
    items = [item for item in guide_catalog.catalog(code) if item["kind"] == "template"]
    return {"count": len(items), "language": code, "templates": items}


@router.get("/procedures")
async def agent_procedures(
    lang: str = "",
    current_user: User = Depends(get_current_user),
):
    """Step-by-step administrative procedures with their governing instrument."""
    code = _catalog_lang(lang)
    items = [item for item in guide_catalog.catalog(code) if item["kind"] == "procedure"]
    return {"count": len(items), "language": code, "procedures": items}


@router.get("/article")
async def agent_article(
    citation: str,
    language: str = "",
    current_user: User = Depends(get_current_user),
):
    """Quote one exact Algerian statutory article from the bundled corpus."""
    text = (citation or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Citation is empty.")
    lang = _catalog_lang(language)
    found = await legal_refs.lookup(text, lang, fast=True, country="DZ")
    if not found:
        raise HTTPException(
            status_code=404, detail="No bundled Algerian text matched that citation."
        )
    result = legal_refs.compose(found, lang)
    result.update(
        {
            "language": lang,
            "citation": found.get("citation") or {},
            "source_url": found.get("url", ""),
            "journal_url": found.get("journal_url", ""),
            "source": found.get("source", "legal_seed"),
        }
    )
    return result


@router.get("/corpus/search")
async def agent_corpus_search(
    question: str,
    language: str = "",
    limit: int = 6,
    current_user: User = Depends(get_current_user),
):
    """Retrieve real article text from the full bundled Algerian-law corpus."""
    text = (question or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Question is empty.")
    lang = _catalog_lang(language)
    size = max(1, min(int(limit or 6), 12))
    hits = corpus_search.search(text, lang, limit=size)
    return {
        "language": lang,
        "question": text,
        "legal_corpus": legal_refs.corpus_stats(),
        "count": len(hits),
        "articles": [
            {
                "law": hit.get("key", ""),
                "article": hit.get("n", ""),
                "suffix": hit.get("suffix", ""),
                "language": hit.get("lang", ""),
                "heading": hit.get("heading", ""),
                "text": hit.get("text", ""),
                "url": corpus_search.public_url(hit),
                "score": hit.get("score", 0),
            }
            for hit in hits
        ],
        "citations": corpus_search.citations_from_hits(hits, lang),
    }


@router.get("/tools")
async def agent_tools(current_user: User = Depends(get_current_user)):
    """Machine-readable catalogue of Ostade's grounded legal tools.

    External agents can use this to discover the same operations exposed to the
    assistant: exact-article lookup, full-corpus article search, citation
    checking, templates and procedures.
    """
    return {
        "name": "Ostade legal tools",
        "version": "1.1",
        "tools": [
            {
                "name": "get_article",
                "description": "Quote an exact article from the bundled full Algerian-law corpus (36 laws in Arabic and French).",
                "endpoint": "GET /api/agent/article",
                "input": {"citation": "string", "language": "ar|fr|en"},
            },
            {
                "name": "search_corpus",
                "description": "Retrieve the real statutory articles relevant to a natural-language question; no web result is treated as a statute.",
                "endpoint": "GET /api/agent/corpus/search",
                "input": {"question": "string", "language": "ar|fr|en", "limit": "1-12"},
            },
            {
                "name": "verify_citations",
                "description": "Check each article citation in a text against bundled Algerian legal texts and report in force / amended / repealed / unverified.",
                "endpoint": "POST /api/agent/verify-citations",
                "input": {"text": "string", "language": "ar|fr|en"},
            },
            {
                "name": "get_templates",
                "description": "List fill-in legal templates with verified article bases.",
                "endpoint": "GET /api/agent/templates",
                "input": {"language": "ar|fr|en"},
            },
            {
                "name": "get_procedures",
                "description": "List guided administrative procedures with their governing instrument.",
                "endpoint": "GET /api/agent/procedures",
                "input": {"language": "ar|fr|en"},
            },
            {
                "name": "get_sources",
                "description": "List the curated Algerian legal sources used for research.",
                "endpoint": "GET /api/agent/sources",
                "input": {"language": "ar|fr|en"},
            },
        ],
    }


@router.get("/providers")
async def agent_providers(current_user: User = Depends(get_current_user)):
    """Catalogue for the "bring your own key" settings screen."""
    return {
        "providers": catalog(),
        "default_provider": normalize_provider(settings.AGENT_LLM_PROVIDER or "local"),
    }


@router.post("/test")
async def agent_test_provider(
    payload: AgentProbePayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Verify a key/model combination with one small request.

    The key is used for this check only; nothing is written to the account.
    """
    row = await _load_agent_row(db, current_user)
    config = resolve_provider(_probe_override(row, payload))
    return await probe_provider(config)


@router.post("/models")
async def agent_models(
    payload: AgentProbePayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List the models a provider exposes for this key.

    OpenAI-compatible vendors and local servers all use the same ``/models``
    shape. Claude has its own Models API and Gemini lists models under
    ``v1beta/models``; both are handled natively so the dropdown reflects what
    the member's account can actually use instead of a stale hard-coded list.
    """
    row = await _load_agent_row(db, current_user)
    config = resolve_provider(_probe_override(row, payload))
    if not config.ready:
        raise HTTPException(
            status_code=400,
            detail=f"{config.label} needs a key, base URL and model first.",
        )

    headers = {
        "Accept": "application/json",
        "User-Agent": _MODELS_USER_AGENT,
    }
    if config.kind == "claude":
        base = config.base_url.rstrip("/")
        if not base.endswith("/v1"):
            base = f"{base}/v1"
        headers["x-api-key"] = config.api_key
        headers["anthropic-version"] = "2023-06-01"
    elif config.kind == "gemini":
        base = config.base_url.rstrip("/")
        headers["x-goog-api-key"] = config.api_key
    else:
        base = _openai_base(config.base_url)
        if config.api_key:
            headers["Authorization"] = f"Bearer {config.api_key}"

    url = f"{base}/models"
    try:
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=False) as client:
            response = await client.get(url, headers=headers)
        response.raise_for_status()
        data: Any = response.json()
    except httpx.HTTPStatusError as error:
        detail = ""
        try:
            detail = (error.response.text or "")[:240]
        except Exception:
            pass
        if config.api_key:
            detail = detail.replace(config.api_key, "[key]")
        suffix = f" {detail.strip()}" if detail.strip() else ""
        raise HTTPException(
            status_code=502,
            detail=(
                f"{config.label} did not list its models (HTTP "
                f"{error.response.status_code}).{suffix}"
            ),
        )
    except Exception:
        raise HTTPException(
            status_code=502,
            detail=f"Could not reach {config.label} to list models.",
        )

    rows = data.get("data") if isinstance(data, dict) else data
    if config.kind == "gemini" and isinstance(data, dict):
        rows = data.get("models")
    models: List[str] = []
    if isinstance(rows, list):
        for item in rows:
            if isinstance(item, str):
                name = item
            elif isinstance(item, dict):
                # Gemini returns "models/gemini-..." plus a methods list.
                if config.kind == "gemini":
                    methods = item.get("supportedGenerationMethods") or []
                    if methods and "generateContent" not in methods:
                        continue
                name = str(item.get("id") or item.get("name") or "").strip()
                if name.startswith("models/"):
                    name = name[len("models/"):]
            else:
                name = ""
            if name and name not in models:
                models.append(name)
    return {
        "base_url": base,
        "models": models,
        "provider": config.provider,
        "model": config.model,
    }


def _is_private_host(host: str) -> bool:
    """True for loopback, LAN addresses and mDNS names.

    The detection endpoint only talks to model servers the member runs on their
    own machine or local network, so it must never be usable as a generic
    server-side request proxy for the public internet.
    """
    host = (host or "").strip().strip("[]").lower().rstrip(".")
    if not host:
        return False
    if host in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
        return True
    if host.endswith(".local") or host.endswith(".lan") or host.endswith(".internal"):
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    return bool(address.is_loopback or address.is_private or address.is_link_local)


def _openai_base(base_url: str) -> str:
    """Normalise a local server URL to its OpenAI-compatible ``/v1`` root."""
    base = _clean_base_url(base_url)
    parsed = urlparse(base)
    path = (parsed.path or "").rstrip("/")
    if path.endswith("/chat/completions"):
        path = path[: -len("/chat/completions")].rstrip("/")
    if not path:
        path = "/v1"
    elif not path.endswith("/v1"):
        path = f"{path}/v1"
    return f"{parsed.scheme}://{parsed.netloc}{path}"


@router.get("/local-models")
async def agent_local_models(
    base_url: str = "",
    current_user: User = Depends(get_current_user),
):
    """List the models a local server (Ollama, LM Studio, llama.cpp, …) exposes.

    Only loopback and private-network addresses are probed. The reply is used
    to fill the model picker, so members never have to guess an exact id.
    """
    base = _openai_base(base_url)
    parsed = urlparse(base)
    if not _is_private_host(parsed.hostname or ""):
        raise HTTPException(
            status_code=400,
            detail="Only model servers on this computer or your local network can be detected.",
        )
    try:
        async with httpx.AsyncClient(timeout=4.0, follow_redirects=False) as client:
            response = await client.get(f"{base}/models", headers={"Accept": "application/json"})
        response.raise_for_status()
        payload: Any = response.json()
    except Exception:
        raise HTTPException(
            status_code=502,
            detail=f"No model server answered at {base}. Start it first, then try again.",
        )
    rows = payload.get("data") if isinstance(payload, dict) else payload
    models: List[str] = []
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, str):
                name = row
            elif isinstance(row, dict):
                name = str(row.get("id") or row.get("name") or "").strip()
            else:
                name = ""
            if name and name not in models:
                models.append(name)
    return {"base_url": base, "models": models}


@router.get("/settings")
async def get_agent_settings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = await _load_agent_row(db, current_user)
    return _settings_snapshot(row)


@router.put("/settings")
async def save_agent_settings(
    payload: AgentConfigPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Save the member's own provider and key.

    Keys are only ever returned masked; sending ``api_key: null`` keeps the
    existing secret, an empty string clears it.
    """
    provider = normalize_provider(payload.provider)
    if provider not in PROVIDERS:
        raise HTTPException(status_code=400, detail="Unknown provider.")

    row = await _load_agent_row(db, current_user)
    if row is None:
        row = AgentSettings(user_id=current_user.id)
        db.add(row)

    previous = normalize_provider(row.provider or "")

    # A pasted key may belong to a different catalogue entry than the one the
    # member selected (most often a Groq ``gsk_`` key in the xAI Grok field).
    # Store it where it belongs and switch, instead of failing later with HTTP 400.
    redirected = False
    if payload.api_key:
        detected = provider_for_key(payload.api_key.strip())
        if detected and detected != provider and detected in PROVIDERS:
            provider = detected
            redirected = True
    switched = bool(previous) and previous != provider

    row.provider = provider
    if payload.api_key is not None:
        keys = _load_keys(row)
        key = payload.api_key.strip()
        stale = [
            name
            for name, value in keys.items()
            if value and value.strip() == key and name != provider
        ]
        for name in stale:
            keys.pop(name, None)
        if key:
            keys[provider] = key
        else:
            keys.pop(provider, None)
        row.keys_json = json.dumps(keys)
    # ``base_url`` and ``model`` are provider-specific. When the member switches
    # provider without sending new values, drop the old ones so the catalogue
    # defaults apply instead of leaking, say, a Gemini model id into OpenAI.
    # A redirected key also carried the old provider's base URL and model in
    # the form (the UI always sends both). Drop them so the detected provider's
    # catalogue defaults apply; keeping "api.x.ai" + "grok-3-mini" under Groq
    # would fail exactly like the wrong key did.
    if redirected:
        row.base_url = ""
        row.model = ""
    else:
        if payload.base_url is not None:
            row.base_url = _clean_base_url(payload.base_url)
        elif switched:
            row.base_url = ""
        if payload.model is not None:
            row.model = payload.model.strip()
        elif switched:
            row.model = ""

    if provider == "custom" and (not row.base_url or not row.model):
        raise HTTPException(
            status_code=400,
            detail="A custom endpoint needs both a base URL and a model name.",
        )

    await db.commit()
    await db.refresh(row)
    return _settings_snapshot(row)


@router.delete("/settings")
async def reset_agent_settings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove the member's override and fall back to the server default."""
    row = await _load_agent_row(db, current_user)
    if row is not None:
        await db.delete(row)
        await db.commit()
    return _settings_snapshot(None)


@router.post("/chat")
async def agent_chat(
    payload: ChatPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message is empty.")
    _require_access(current_user)
    row = await _load_agent_row(db, current_user)
    result = await answer_question(
        message,
        payload.language,
        payload.history,
        payload.mode or "normal",
        agent=_agent_override(row),
        fast=bool(payload.fast),
        country=_country_for(payload, current_user),
        user_key=str(current_user.id),
    )
    result["member"] = current_user.username
    return result


@router.post("/chat/stream")
async def agent_chat_stream(
    payload: ChatPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Same answer pipeline as /chat, but tokens are streamed as they arrive.

    The UI shows the first words almost immediately instead of waiting for the
    slow CPU model to finish the whole answer.
    """
    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message is empty.")
    _require_access(current_user)
    member = current_user.username
    row = await _load_agent_row(db, current_user)
    override = _agent_override(row)
    country = _country_for(payload, current_user)
    queue: asyncio.Queue = asyncio.Queue()

    async def emit_token(text: str) -> None:
        await queue.put(("token", text))

    async def produce() -> None:
        try:
            result = await answer_question(
                message,
                payload.language,
                payload.history,
                payload.mode or "normal",
                on_token=emit_token,
                agent=override,
                fast=bool(payload.fast),
                country=country,
                user_key=str(current_user.id),
            )
            result["member"] = member
            await queue.put(("final", result))
        except Exception as error:  # pragma: no cover - defensive
            await queue.put(("error", str(error)))
        finally:
            await queue.put(("done", None))

    task = asyncio.create_task(produce())

    async def events():
        try:
            while True:
                kind, data = await queue.get()
                if kind == "done":
                    break
                if kind == "final":
                    yield _sse_event("final", result=data)
                elif kind == "error":
                    yield _sse_event("error", detail=data)
                else:
                    yield _sse_event("token", text=data)
        finally:
            if not task.done():
                task.cancel()
                try:
                    await task
                except BaseException:
                    pass

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/research/stream")
async def agent_research_stream(
    payload: ResearchPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Deep research: search, download, read and synthesise a dossier.

    Progress is streamed as SSE: ``status``, ``search``, ``source``, ``token``
    (the model writing the final answer), then ``final`` with the saved
    dossier. Downloads and the dossier stay on this device.
    """
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="The research question is empty.")
    _require_access(current_user)
    row = await _load_agent_row(db, current_user)
    override = _agent_override(row)
    country = _country_for(payload, current_user)

    async def events():
        try:
            async for event in research_engine.stream_research(
                question, payload.language, override, country=country
            ):
                kind = str(event.pop("type", "status"))
                yield _sse_event(kind, **event)
        except Exception as error:  # pragma: no cover - defensive
            yield _sse_event("error", detail=str(error))

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/research")
async def agent_research_library(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
):
    """Saved research dossiers, newest first."""
    return {"items": research_engine.list_dossiers(max(1, min(limit, 200)))}


@router.get("/research/{research_id}")
async def agent_research_item(
    research_id: str,
    current_user: User = Depends(get_current_user),
):
    dossier = research_engine.load_dossier(research_id)
    if not dossier:
        raise HTTPException(status_code=404, detail="This dossier was not found.")
    return dossier


@router.delete("/research/{research_id}")
async def agent_research_delete(
    research_id: str,
    current_user: User = Depends(get_current_user),
):
    if not research_engine.delete_dossier(research_id):
        raise HTTPException(status_code=404, detail="This dossier was not found.")
    return {"deleted": True, "id": research_id}


@router.get("/research/{research_id}/files/{filename}")
async def agent_research_file(
    research_id: str,
    filename: str,
    current_user: User = Depends(get_current_user),
):
    path = research_engine.dossier_file(research_id, filename)
    if not path:
        raise HTTPException(status_code=404, detail="This document was not found.")
    media_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return FileResponse(
        path,
        media_type=media_type,
        filename=path.name,
        headers={"Cache-Control": "private, max-age=3600"},
    )


@router.post("/analyze")
async def agent_analyze(
    file: UploadFile = File(...),
    language: str = Form(""),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    plan = effective_plan(current_user)
    _require_access(current_user)
    plan_limit = get_file_size_limit(plan)
    limit = min(MAX_ANALYSIS_BYTES, plan_limit)
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(data) > limit:
        raise HTTPException(
            status_code=413,
            detail=f"File too large for analysis. Maximum is {limit // (1024 * 1024)} MB.",
        )
    try:
        text, kind = extract_document(file.filename or "document", data)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not read this file. Try a PDF, DOCX, TXT or a clear image.",
        )
    result = analyze_document(text, file.filename or "", language or None, kind)
    # Keep the extracted text so a follow-up in the chat can ask about the
    # document instead of being told it was never seen.
    member_sources.remember_document(
        str(current_user.id), file.filename or "Uploaded document", text, kind
    )
    result["member"] = current_user.username
    return result


@router.post("/analyze-text")
async def agent_analyze_text(
    payload: AnalyzePayload,
    current_user: User = Depends(get_current_user),
):
    _require_access(current_user)
    result = analyze_document(
        payload.text,
        payload.filename or "pasted-text.txt",
        payload.language or None,
        "text",
    )
    member_sources.remember_document(
        str(current_user.id),
        payload.filename or "Pasted text",
        payload.text,
        "text",
    )
    result["member"] = current_user.username
    return result


@router.post("/transcribe")
async def agent_transcribe(
    file: UploadFile = File(...),
    language: str = Form(""),
    current_user: User = Depends(get_current_user),
):
    """Turn a microphone recording into text, fully offline."""
    _require_access(current_user)
    if not speech_available():
        raise HTTPException(
            status_code=503,
            detail="Speech recognition is not installed with this build. Type your question instead.",
        )
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="The recording is empty.")
    if len(data) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="The recording is too long.")
    text = await transcribe_audio(data, language)
    requested = (language or "").strip().lower()
    detected = guess_language(text, requested if requested in ("ar", "fr", "en") else "fr")
    return {
        "text": text,
        "language": detected,
        "requested_language": requested or None,
        "engine": "whisper",
    }


@router.post("/speech")
async def agent_speech(
    payload: SpeechPayload,
    current_user: User = Depends(get_current_user),
):
    """Return natural male speech (MP3) for an answer."""
    _require_access(current_user)
    audio = await synthesize_speech(payload.text, payload.language or "fr")
    if not audio:
        raise HTTPException(
            status_code=503,
            detail="The natural voice is unavailable right now. Check the connection or use the device voice.",
        )
    return Response(
        content=audio,
        media_type="audio/mpeg",
        headers={"Cache-Control": "private, max-age=86400"},
    )
