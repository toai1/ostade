"""Tools the Ostade assistant can call while it answers.

The model is not asked to *know* Algerian law from memory. Before it writes,
it can call these tools to read the real instruments, quote an exact article,
check a citation, read a document the member uploaded (including OCR text
extracted from scans), or search the curated web sources.

Every tool returns a compact JSON string. All of them are defensive: a tool
must never raise into the answer pipeline, and a failure is reported as data
so the model can say what it could not read instead of inventing it.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Sequence

from app.agent import citations as citation_engine
from app.agent import corpus_search
from app.agent import legal_refs
from app.agent import member_sources

MAX_TOOL_CHARS = 14_000
_UPLOAD_KINDS = {"pdf", "docx", "doc", "image", "scan", "text", "txt", "ocr"}


def _clip(value: Any, limit: int = 4_000) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _json(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Schemas (OpenAI function-calling format)
# ---------------------------------------------------------------------------

def tool_specs() -> List[Dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": "search_legal_corpus",
                "description": (
                    "Search the bundled Algerian legal library (36 laws, code and "
                    "statute articles) with a natural-language question. Returns the "
                    "most relevant real articles with their law, article number and text."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "question": {"type": "string", "description": "What to look for."},
                        "limit": {"type": "integer", "minimum": 1, "maximum": 8},
                    },
                    "required": ["question"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "get_article",
                "description": (
                    "Quote one exact article from a named Algerian code or law, e.g. "
                    "'article 172 du code civil' or 'ordonnance 75-58 article 172'."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "citation": {"type": "string", "description": "Law name plus article number."},
                    },
                    "required": ["citation"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "verify_citations",
                "description": (
                    "Check every article citation in a piece of text against the "
                    "bundled laws and report whether each one is found, amended or "
                    "cannot be verified."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string", "description": "Text containing citations."},
                    },
                    "required": ["text"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "read_uploaded_document",
                "description": (
                    "Read the full text of a document the member uploaded earlier in "
                    "this workspace (PDF, Word, photo or scan already OCR'd). Use it "
                    "when an excerpt in the prompt is not enough."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {
                            "type": "string",
                            "description": "Part of the document name; empty reads the most recent.",
                        },
                    },
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "search_sources",
                "description": (
                    "Search the curated web sources for context the bundled library "
                    "does not cover (Official Journal notices, other countries, "
                    "practice notes)."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                    },
                    "required": ["query"],
                },
            },
        },
    ]


# ---------------------------------------------------------------------------
# Executors
# ---------------------------------------------------------------------------

def _search_corpus(arguments: Dict[str, Any], language: str) -> str:
    question = str(arguments.get("question") or "").strip()
    if not question:
        return _json({"error": "empty question"})
    try:
        limit = max(1, min(int(arguments.get("limit") or 5), 8))
    except (TypeError, ValueError):
        limit = 5
    hits = corpus_search.search(question, language, limit)
    rows = []
    for hit in hits[:limit]:
        rows.append(
            {
                "law": hit.get("key", ""),
                "article": hit.get("n", ""),
                "heading": _clip(hit.get("heading", ""), 160),
                "text": _clip(hit.get("text", ""), 1_200),
                "language": hit.get("lang", ""),
                "url": corpus_search.public_url(hit),
                "score": round(float(hit.get("score") or 0), 2),
            }
        )
    return _json({"count": len(rows), "articles": rows})


def _get_article(arguments: Dict[str, Any], language: str) -> str:
    citation = str(arguments.get("citation") or "").strip()
    parsed = legal_refs.parse_citation(citation)
    if not parsed:
        return _json(
            {
                "error": (
                    "No article number with a recognised law name. Ask for the law "
                    "name and article number, or use search_legal_corpus."
                )
            }
        )
    found = legal_refs.corpus_lookup(
        parsed["code"], parsed["article"], parsed.get("suffix", ""), language
    )
    if not found:
        return _json(
            {
                "error": "This article is not in the bundled corpus.",
                "law": parsed["code"],
                "article": parsed["article"],
            }
        )
    code = found.get("code") or {}
    article = found.get("article") or {}
    titles = code.get("titles") or {}
    instruments = code.get("instrument") or {}
    wanted = language if language in ("ar", "fr", "en") else "en"
    title = (
        titles.get(wanted)
        or titles.get("en")
        or titles.get("fr")
        or code.get("key")
        or parsed["code"]
    )
    instrument = (
        instruments.get(wanted) or instruments.get("en") or instruments.get("fr") or ""
    )
    return _json(
        {
            "law": title,
            "instrument": instrument,
            "article": article.get("number") or parsed["article"],
            "language": found.get("language", ""),
            "text": _clip(article.get("text", ""), 3_500),
            "notes": _clip(article.get("notes", ""), 400),
            "amended": bool(article.get("amended")),
            "repealed": bool(article.get("repealed")),
            "url": found.get("url", ""),
        }
    )


def _verify(arguments: Dict[str, Any], language: str) -> str:
    text = str(arguments.get("text") or "").strip()
    if not text:
        return _json({"error": "empty text"})
    report = citation_engine.parse_references(text)
    if not report:
        return _json(
            {
                "count": 0,
                "references": [],
                "note": (
                    "No citation pairing a law name with an article number was found. "
                    "Numbers alone are ambiguous and are not checked."
                ),
            }
        )
    rows = []
    for reference in report[:10]:
        found = legal_refs.corpus_lookup(
            reference["code"],
            reference["article"],
            reference.get("suffix", ""),
            language,
        )
        if not found:
            status = "not_in_corpus"
            label = ""
        else:
            article = found.get("article") or {}
            if article.get("repealed"):
                status = "repealed"
            elif article.get("amended"):
                status = "amended"
            else:
                status = "in_force"
            titles = (found.get("code") or {}).get("titles") or {}
            label = titles.get(language) or titles.get("en") or ""
        rows.append(
            {
                "raw": _clip(reference.get("raw", ""), 120),
                "law": label or reference.get("code", ""),
                "article": reference.get("article", ""),
                "status": status,
            }
        )
    return _json({"count": len(rows), "references": rows})


def _read_document(arguments: Dict[str, Any], user_key: str) -> str:
    wanted = str(arguments.get("title") or "").strip().casefold()
    try:
        memory = member_sources.load_memory(user_key) if user_key else []
    except Exception:
        memory = []
    documents = [
        item
        for item in memory
        if item.get("uploaded")
        or str(item.get("kind") or "").lower() in _UPLOAD_KINDS
        or str(item.get("source") or "").lower().startswith("uploaded")
    ]
    if not documents:
        return _json({"error": "No uploaded document is stored for this member."})
    chosen = None
    if wanted:
        for item in documents:
            title = str(item.get("title") or "").casefold()
            if wanted in title or title in wanted:
                chosen = item
                break
    chosen = chosen or documents[0]
    text = str(chosen.get("text") or chosen.get("extract") or "")
    return _json(
        {
            "title": chosen.get("title", ""),
            "kind": chosen.get("kind", ""),
            "chars": len(text),
            "text": _clip(text, 9_000),
            "truncated": len(text) > 9_000,
        }
    )


async def _search_sources(arguments: Dict[str, Any], language: str) -> str:
    query = str(arguments.get("query") or "").strip()
    if not query:
        return _json({"error": "empty query"})
    from app.agent import websearch

    try:
        rows = await websearch.search(None, query, 4)
    except Exception as error:  # pragma: no cover - network dependent
        return _json({"error": f"web search failed: {type(error).__name__}"})
    return _json(
        {
            "count": len(rows),
            "results": [
                {
                    "title": _clip(row.get("title", ""), 160),
                    "url": row.get("url", ""),
                    "snippet": _clip(row.get("snippet", ""), 400),
                }
                for row in rows[:4]
            ],
        }
    )


async def run_tool(
    name: str,
    arguments: Dict[str, Any],
    *,
    language: str = "en",
    user_key: str = "",
) -> str:
    """Execute one tool call and return JSON text (never raises)."""
    import asyncio

    try:
        if name == "search_legal_corpus":
            text = await asyncio.to_thread(_search_corpus, arguments, language)
        elif name == "get_article":
            text = await asyncio.to_thread(_get_article, arguments, language)
        elif name == "verify_citations":
            text = await asyncio.to_thread(_verify, arguments, language)
        elif name == "read_uploaded_document":
            text = await asyncio.to_thread(_read_document, arguments, user_key)
        elif name == "search_sources":
            text = await _search_sources(arguments, language)
        else:
            text = _json({"error": f"unknown tool: {name}"})
    except Exception as error:  # pragma: no cover - defensive
        text = _json({"error": f"{name} failed: {type(error).__name__}"})
    if len(text) > MAX_TOOL_CHARS:
        text = text[:MAX_TOOL_CHARS] + "…"
    return text


def summarise(results: Sequence[str], limit: int = 13_000) -> str:
    """Join tool outputs into one block that stays inside the prompt budget."""
    joined = "\n\n".join(part for part in results if part)
    if len(joined) <= limit:
        return joined
    return joined[:limit] + "\n…"


__all__ = ["tool_specs", "run_tool", "summarise"]
