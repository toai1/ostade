"""Sources the member supplies during a conversation.

Members often paste a list of links, paste the text of a law, or attach a
document and then ask a question about it. Those sources must be read and used
before Ostade falls back to a web search — otherwise the assistant answers from
whatever it finds on the internet and ignores the material it was given.

This module is deliberately independent of the answer pipeline:

* :func:`extract_links` finds URLs (plain and Markdown links) in a message;
* :func:`pasted_text` recognises pasted source material;
* :func:`read_urls` downloads and extracts each URL with the same SSRF-safe
  helpers used by deep research;
* :func:`remember` / :func:`load_memory` keep the most recent sources per member
  so a follow-up ("what does it say about notice?") still has the material
  after the client transcript has been truncated.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import threading
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Sequence, Tuple
from urllib.parse import urlparse

import httpx

from app.core.config import settings

MAX_URLS = 6
MAX_DOWNLOAD_BYTES = 6 * 1024 * 1024
MAX_SOURCE_CHARS = 8_000
MAX_TOTAL_CHARS = 24_000
MAX_MEMORY_SOURCES = 8
MEMORY_TTL_DAYS = 14

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/121.0 Safari/537.36 Ostade/1.1"
)

_URL_RE = re.compile(r"https?://[^\s<>'\"\])}،؛]+", re.IGNORECASE)
_MD_LINK_RE = re.compile(
    r"\[([^\]\n]{1,300})\]\(\s*<?(https?://[^)>\s]+)>?\s*\)", re.IGNORECASE
)
_TRAILING = ".,;:!?…'\"»”’)]}"

_SOURCE_MARKERS = re.compile(
    r"\b(sources?|references?|links?|documents?|pi[eè]ces?|textes?|"
    r"المصادر|المراجع|الروابط|الوثائق|المستندات|النصوص)\s*[:：]",
    re.IGNORECASE,
)

_REFERENCE_TERMS = re.compile(
    r"\b(sources?|references?|links?|documents?|doc|file|files|attachments?|"
    r"uploads?|pasted|provided|above|these|those|this|it|them|summari[sz]e|"
    r"summary|say|says|state|states|mention|mentions)\b"
    r"|\b(pi[eè]ces?|documents?|fichiers?|sources?|liens?|textes?|ci-dessus|"
    r"ces|cet|cette|jointe?s?|r[eé]sume|r[eé]sumer|dis|dit|mentionne)\b"
    r"|المصادر|المراجع|الروابط|الوثائق|المستندات|المستند|الوثيقة|الملف|المرفق|"
    r"النص|أعلاه|هذه|هذا|ذلك|منها|منه|فيها|فيه|لخّص|لخص|ملخص|ماذا يقول|ماذا تقول",
    re.IGNORECASE,
)

_PRONOUN_TERMS = re.compile(
    r"\b(it|this|that|these|those|they|them|same|also|such)\b"
    r"|\b(ça|cela|ceci|pareil|aussi|ces|cette)\b"
    r"|هذا|هذه|ذلك|تلك|نفس|كذلك|أيضا|أيضًا|فيه|فيها|منه|منها",
    re.IGNORECASE,
)

_memory_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Extraction
# ---------------------------------------------------------------------------


def _clean_url(value: str) -> str:
    url = (value or "").strip()
    while url and url[-1] in _TRAILING:
        url = url[:-1]
    return url


def extract_links(text: str, limit: int = MAX_URLS) -> List[Dict[str, str]]:
    """Return ``{title, url}`` for every URL in ``text``, in order, unique.

    Markdown links keep their label as the title; raw URLs use the URL itself
    until the page title is known.
    """
    value = str(text or "")
    found: List[Dict[str, str]] = []
    seen = set()

    def add(title: str, url: str) -> None:
        clean = _clean_url(url)
        key = clean.lower().rstrip("/")
        if not clean or key in seen or len(found) >= limit:
            return
        seen.add(key)
        found.append({"title": (title or clean).strip(), "url": clean})

    for match in _MD_LINK_RE.finditer(value):
        add(match.group(1), match.group(2))
        value = value.replace(match.group(0), " ")
    for match in _URL_RE.finditer(value):
        add("", match.group(0))
    return found


def has_links(text: str) -> bool:
    return bool(extract_links(text, limit=1))


def question_text(text: str) -> str:
    """The member's words without the URLs they pasted."""
    value = _MD_LINK_RE.sub(lambda match: match.group(1), str(text or ""))
    value = _URL_RE.sub(" ", value)
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


def pasted_text(text: str) -> str:
    """Return pasted source material, or ``""`` for an ordinary question.

    A normal question can be long; source material is recognised by its shape:
    a ``Sources:`` heading, a long multi-line block, or a very long pasted body.
    """
    value = str(text or "").strip()
    if not value:
        return ""
    body = question_text(value)
    if not body:
        return ""
    if _SOURCE_MARKERS.search(body) and len(body) >= 240:
        return body[:MAX_SOURCE_CHARS]
    lines = [line for line in body.splitlines() if line.strip()]
    if len(body) >= 700 and len(lines) >= 6:
        return body[:MAX_SOURCE_CHARS]
    if len(body) >= 1_800:
        return body[:MAX_SOURCE_CHARS]
    return ""


def question_without_sources(text: str) -> str:
    """Keep the member's prompt while excluding long pasted source material."""
    value = question_text(text)
    marker = _SOURCE_MARKERS.search(value)
    if marker:
        return value[: marker.start()].strip()
    if not pasted_text(text):
        return value
    question_end = re.search(r"[?؟](?:[ \t]*\r?\n|$)", value)
    if question_end and question_end.start() < 500:
        return value[: question_end.end()].strip()
    heading_end = re.search(r":(?:[ \t]*\r?\n|[ \t]+)", value)
    if heading_end and heading_end.start() < 300:
        return value[: heading_end.start()].strip()
    lines = [line.strip() for line in value.splitlines() if line.strip()]
    if len(lines) > 1 and len(lines[0]) <= 300:
        return lines[0]
    return ""


def wants_saved_sources(text: str) -> bool:
    """True when the message probably refers to sources from an earlier turn."""
    value = str(text or "").strip()
    if not value:
        return False
    if _REFERENCE_TERMS.search(value) and len(value) <= 600:
        return True
    words = re.findall(r"[^\s]+", value)
    return len(words) <= 12 and bool(_PRONOUN_TERMS.search(value))


# ---------------------------------------------------------------------------
# Downloading links
# ---------------------------------------------------------------------------


def _source_title(link: Dict[str, str], page_title: str, final_url: str) -> str:
    title = (page_title or "").strip()
    if title:
        return title[:300]
    label = (link.get("title") or "").strip()
    if label and not label.lower().startswith(("http://", "https://")):
        return label[:300]
    return final_url[:300]


async def fetch_url(
    link: Dict[str, str], timeout: float = 12.0
) -> Optional[Dict[str, Any]]:
    """Download one URL and extract its readable text.

    Returns a source dictionary even when the page cannot be read, so the answer
    can name the link it could not use instead of silently ignoring it.
    """
    from app.agent import research as research_engine

    requested = str(link.get("url") or "").strip()
    safe = await research_engine._safe_url(requested)
    if not safe:
        return {
            "title": (link.get("title") or requested)[:300],
            "url": requested,
            "source": (urlparse(requested).hostname or "Link").lower(),
            "text": "",
            "extract": "",
            "kind": "link",
            "provided": True,
            "fetch_error": "blocked",
        }

    headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    try:
        async with httpx.AsyncClient(
            headers=headers, follow_redirects=True, max_redirects=4
        ) as client:
            async with client.stream("GET", safe, timeout=timeout) as response:
                if response.status_code >= 400:
                    raise ValueError(f"HTTP {response.status_code}")
                final_url = str(response.url)
                content_type = response.headers.get("content-type", "")
                chunks: List[bytes] = []
                total = 0
                async for chunk in response.aiter_bytes():
                    if not chunk:
                        continue
                    total += len(chunk)
                    if total > MAX_DOWNLOAD_BYTES:
                        break
                    chunks.append(chunk)
                data = b"".join(chunks)
    except Exception:
        return {
            "title": (link.get("title") or requested)[:300],
            "url": requested,
            "source": (urlparse(requested).hostname or "Link").lower(),
            "text": "",
            "extract": "",
            "kind": "link",
            "provided": True,
            "fetch_error": "unreachable",
        }

    if not data:
        return {
            "title": (link.get("title") or requested)[:300],
            "url": requested,
            "source": (urlparse(requested).hostname or "Link").lower(),
            "text": "",
            "extract": "",
            "kind": "link",
            "provided": True,
            "fetch_error": "empty",
        }

    filename = research_engine._safe_filename(final_url, content_type, "source")
    kind = research_engine._kind_for(content_type, filename)
    page_title, text = research_engine._extract_for(
        kind, data, content_type, filename
    )
    text = research_engine._normalise_text(
        text, _source_title(link, page_title, final_url)
    )
    title = _source_title(link, page_title, final_url)
    host = (urlparse(final_url).hostname or "").lower()
    if not text:
        return {
            "title": title,
            "url": final_url,
            "requested_url": requested,
            "source": host or "Link",
            "text": "",
            "extract": "",
            "kind": kind,
            "provided": True,
            "fetch_error": "no_text",
        }
    return {
        "title": title,
        "url": final_url,
        "requested_url": requested,
        "source": host or "Link",
        "text": text[:MAX_SOURCE_CHARS],
        "extract": research_engine._trim(text, 1600),
        "kind": kind,
        "chars": len(text),
        "provided": True,
        "fetched_at": datetime.utcnow().isoformat(timespec="seconds") + "Z",
    }


async def read_urls(
    links: Sequence[Dict[str, str]],
    timeout: float = 12.0,
    total_timeout: float = 14.0,
) -> List[Dict[str, Any]]:
    """Fetch links concurrently, never longer than ``total_timeout``."""
    wanted = list(links)[:MAX_URLS]
    if not wanted:
        return []
    tasks = [asyncio.create_task(fetch_url(link, timeout)) for link in wanted]
    done, pending = await asyncio.wait(tasks, timeout=total_timeout)
    for task in pending:
        task.cancel()
    results: List[Optional[Dict[str, Any]]] = []
    for task in tasks:
        if task.cancelled() or not task.done():
            results.append(None)
            continue
        try:
            results.append(task.result())
        except Exception:
            results.append(None)
    output: List[Dict[str, Any]] = []
    for link, item in zip(wanted, results):
        if item:
            output.append(item)
        else:
            output.append(
                {
                    "title": (link.get("title") or link.get("url") or "Link")[:300],
                    "url": link.get("url") or "",
                    "source": (urlparse(link.get("url") or "").hostname or "Link").lower(),
                    "text": "",
                    "extract": "",
                    "kind": "link",
                    "provided": True,
                    "fetch_error": "timeout",
                }
            )
    return output


def pasted_source(text: str) -> Dict[str, Any]:
    body = re.sub(r"\s+", " ", str(text or "")).strip()
    title = "Pasted text (member-supplied)"
    return {
        "title": title,
        "url": "",
        "source": "Member-provided text",
        "text": body[:MAX_SOURCE_CHARS],
        "extract": body[:1600],
        "kind": "text",
        "chars": len(body),
        "provided": True,
        "pasted": True,
    }


async def from_message(
    message: str,
    lang: str = "en",
    fast: bool = False,
) -> List[Dict[str, Any]]:
    """All sources explicitly supplied in one message.

    URLs are fetched; pasted material is kept as text. Never performs a web
    search for the question itself.
    """
    sources: List[Dict[str, Any]] = []
    links = extract_links(message)
    if links:
        sources.extend(
            await read_urls(
                links,
                timeout=7.0 if fast else 12.0,
                total_timeout=8.0 if fast else 14.0,
            )
        )
    body = pasted_text(message)
    if body:
        pasted = pasted_source(body)
        # When the same message is mostly URLs, the links already carry the
        # material; do not add a second copy as a "pasted" source.
        if not links or len(body) >= 700:
            sources.append(pasted)
    return sources


# ---------------------------------------------------------------------------
# Per-member memory
# ---------------------------------------------------------------------------


def _memory_root() -> str:
    base = (
        (settings.DATA_DIR or "").strip()
        or os.environ.get("OSTADE_DATA_DIR", "").strip()
        or os.environ.get("MIZAN_DATA_DIR", "").strip()
        or os.path.join(os.getcwd(), "data")
    )
    root = os.path.join(base, "agent_memory")
    try:
        os.makedirs(root, exist_ok=True)
    except OSError:
        return ""
    return root


def _memory_path(user_key: str) -> str:
    root = _memory_root()
    if not root:
        return ""
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(user_key or "guest")).strip("._")
    return os.path.join(root, f"{(safe or 'guest')[:80]}.json")


def _clean_source(source: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if not isinstance(source, dict):
        return None
    text = str(source.get("text") or "")
    if not text:
        return None
    item = {
        "title": str(source.get("title") or source.get("url") or "Source")[:300],
        "url": str(source.get("url") or "")[:2000],
        "source": str(source.get("source") or "Member-provided source")[:200],
        "text": text[:MAX_SOURCE_CHARS],
        "extract": str(source.get("extract") or text[:1600])[:1600],
        "kind": str(source.get("kind") or "text")[:20],
        "chars": int(source.get("chars") or len(text)),
        "provided": True,
        "saved_at": str(
            source.get("saved_at")
            or datetime.utcnow().isoformat(timespec="seconds")
            + "Z"
        ),
    }
    if source.get("pasted"):
        item["pasted"] = True
    if source.get("uploaded"):
        item["uploaded"] = True
    return item


def load_memory(user_key: str) -> List[Dict[str, Any]]:
    """Recently supplied sources for this member, newest first."""
    path = _memory_path(user_key)
    if not path or not os.path.isfile(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, ValueError):
        return []
    rows = raw.get("sources") if isinstance(raw, dict) else raw
    if not isinstance(rows, list):
        return []
    cutoff = datetime.utcnow() - timedelta(days=MEMORY_TTL_DAYS)
    output: List[Dict[str, Any]] = []
    for row in rows:
        item = _clean_source(row) if isinstance(row, dict) else None
        if not item:
            continue
        try:
            saved = datetime.fromisoformat(item["saved_at"].replace("Z", ""))
        except ValueError:
            saved = None
        if saved and saved < cutoff:
            continue
        output.append(item)
        if len(output) >= MAX_MEMORY_SOURCES:
            break
    return output


def remember(user_key: str, sources: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Save newly supplied sources and return the merged memory."""
    if not user_key:
        return []
    incoming = [item for item in (_clean_source(row) for row in sources) if item]
    if not incoming:
        return load_memory(user_key)
    with _memory_lock:
        existing = load_memory(user_key)
        merged: List[Dict[str, Any]] = []
        seen = set()
        for item in incoming + existing:
            key = (item.get("url") or item.get("title") or "").strip().lower()
            if not key or key in seen:
                continue
            seen.add(key)
            merged.append(item)
            if len(merged) >= MAX_MEMORY_SOURCES:
                break
        total = 0
        trimmed: List[Dict[str, Any]] = []
        for item in merged:
            if total >= MAX_TOTAL_CHARS:
                break
            room = MAX_TOTAL_CHARS - total
            copy = dict(item)
            copy["text"] = copy["text"][:room]
            total += len(copy["text"])
            trimmed.append(copy)
        path = _memory_path(user_key)
        if not path:
            return trimmed
        payload = {
            "version": 1,
            "updated_at": datetime.utcnow().isoformat(timespec="seconds") + "Z",
            "sources": trimmed,
        }
        temp = f"{path}.tmp"
        try:
            with open(temp, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, separators=(",", ":"))
            os.replace(temp, path)
        except OSError:
            pass
        return trimmed


def remember_document(
    user_key: str, title: str, text: str, kind: str = "text"
) -> List[Dict[str, Any]]:
    """Remember an uploaded document so the next chat turn can use it."""
    body = str(text or "").strip()
    if not user_key or not body:
        return load_memory(user_key)
    return remember(
        user_key,
        [
            {
                "title": title or "Uploaded document",
                "url": "",
                "source": "Uploaded document",
                "text": body,
                "extract": body[:1600],
                "kind": kind or "text",
                "chars": len(body),
                "provided": True,
                "uploaded": True,
            }
        ],
    )
