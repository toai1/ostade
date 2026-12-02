"""Deep-research engine for Ostade.

The tool is deliberately self-contained and standard-library-first:

1. it turns a question into a small set of web searches, preferring the
   curated Algerian legal sources in :mod:`app.agent.sources`;
2. it downloads the matching pages and documents (HTML, PDF, DOCX, XLSX, CSV,
   text, images via OCR when available), keeps the originals on disk and
   extracts their text;
3. it analyses everything and writes a detailed dossier: answer, key points,
   per-source findings, citations and the downloaded files;
4. when the member's language model is available it is asked to synthesise the
   final answer from the extracts, otherwise a deterministic extractive
   dossier is produced so the tool still works completely offline.

Progress is reported through an async callback so the HTTP layer can stream it
as Server-Sent Events. Every dossier is saved under ``<data>/research/<id>/``
and listed in ``<data>/research/index.json``.
"""

from __future__ import annotations

import asyncio
import hashlib
import html as html_module
import io
import json
import mimetypes
import os
import re
import socket
import tempfile
import time
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, AsyncIterator, Awaitable, Callable, Dict, Iterable, List, Optional, Sequence, Tuple
from urllib.parse import quote, unquote, urlparse

import httpx

from app.agent import jurisdiction as jur
from app.agent import legal_refs
from app.agent import member_sources
from app.agent import sources as source_catalog
from app.agent.speech import plain_speech
from app.core.config import settings

MAX_RESULTS = 10
MAX_PAGES = 8
MAX_DOWNLOAD_BYTES = 12 * 1024 * 1024
MAX_TOTAL_BYTES = 40 * 1024 * 1024
MAX_EXTRACT_CHARS = 160_000
MAX_PROMPT_CHARS = 22_000
HTML_TIMEOUT = 14.0
FETCH_CONCURRENCY = 3

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36 OstadeResearch/1.1"
)

_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"[ \t\r\f\v]+")
_LINES_RE = re.compile(r"\n{3,}")

TEXT_MIMES = {
    "text/html",
    "text/plain",
    "text/xml",
    "application/xhtml+xml",
    "application/xml",
    "application/json",
    "text/csv",
    "application/rtf",
    "text/rtf",
}

EXTENSIONS: Dict[str, str] = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "txt": "text/plain; charset=utf-8",
    "csv": "text/csv; charset=utf-8",
    "json": "application/json; charset=utf-8",
    "xml": "application/xml; charset=utf-8",
    "html": "text/html; charset=utf-8",
}


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def _now() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


def _lang(value: Optional[str]) -> str:
    code = str(value or "").strip().lower()[:2]
    return code if code in ("ar", "fr", "en") else "en"


def _data_root() -> Path:
    base = (
        (settings.DATA_DIR or "").strip()
        or os.environ.get("OSTADE_DATA_DIR", "").strip()
        or os.environ.get("MIZAN_DATA_DIR", "").strip()
        or os.path.join(os.getcwd(), "data")
    )
    root = Path(base) / "research"
    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError:
        root = Path(tempfile.gettempdir()) / "ostade-research"
        root.mkdir(parents=True, exist_ok=True)
    return root


def _index_path() -> Path:
    return _data_root() / "index.json"


def _read_index() -> List[Dict[str, Any]]:
    path = _index_path()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    items = raw.get("items") if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def _write_index(items: Sequence[Dict[str, Any]]) -> None:
    path = _index_path()
    payload = {"version": 1, "items": list(items)[:200]}
    temp = path.with_suffix(".tmp")
    try:
        temp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        os.replace(temp, path)
    except OSError:
        pass


def _index_row(dossier: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": dossier.get("id"),
        "question": dossier.get("question"),
        "language": dossier.get("language"),
        "created_at": dossier.get("created_at"),
        "engine": dossier.get("engine"),
        "source_count": len(dossier.get("sources") or []),
        "file_count": len(dossier.get("files") or []),
        "answer": str(dossier.get("answer") or "")[:600],
        "stats": dossier.get("stats") or {},
    }


def save_dossier(dossier: Dict[str, Any]) -> None:
    root = _data_root()
    folder = root / str(dossier["id"])
    try:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "dossier.json").write_text(
            json.dumps(dossier, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        answer = str(dossier.get("answer") or "")
        if answer:
            (folder / "answer.md").write_text(answer, encoding="utf-8")
    except OSError:
        return
    items = [item for item in _read_index() if item.get("id") != dossier.get("id")]
    items.insert(0, _index_row(dossier))
    _write_index(items)


def list_dossiers(limit: int = 50) -> List[Dict[str, Any]]:
    items = _read_index()
    known = {str(item.get("id")) for item in items}
    changed = False
    # The index is a convenience, not the source of truth: if a write was
    # interrupted (crash, full disk, antivirus lock) the dossier folder is still
    # on disk. Recover those rows so the library never hides saved research.
    try:
        folders = [path for path in _data_root().iterdir() if path.is_dir()]
    except OSError:
        folders = []
    for folder in folders:
        if folder.name in known:
            continue
        dossier = load_dossier(folder.name)
        if not dossier:
            continue
        items.append(_index_row(dossier))
        known.add(folder.name)
        changed = True
    items.sort(key=lambda item: str(item.get("created_at") or ""), reverse=True)
    if changed:
        _write_index(items)
    return items[: max(1, limit)]


def load_dossier(dossier_id: str) -> Optional[Dict[str, Any]]:
    safe = re.sub(r"[^A-Za-z0-9_-]", "", str(dossier_id or ""))
    if not safe:
        return None
    path = _data_root() / safe / "dossier.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def delete_dossier(dossier_id: str) -> bool:
    safe = re.sub(r"[^A-Za-z0-9_-]", "", str(dossier_id or ""))
    if not safe:
        return False
    folder = _data_root() / safe
    removed = False
    try:
        for child in folder.iterdir():
            if child.is_file():
                child.unlink()
        folder.rmdir()
        removed = True
    except OSError:
        removed = False
    items = [item for item in _read_index() if item.get("id") != safe]
    _write_index(items)
    return removed


def dossier_file(dossier_id: str, filename: str) -> Optional[Path]:
    safe_id = re.sub(r"[^A-Za-z0-9_-]", "", str(dossier_id or ""))
    safe_name = os.path.basename(str(filename or ""))
    if not safe_id or not safe_name or safe_name in (".", ".."):
        return None
    path = _data_root() / safe_id / "files" / safe_name
    try:
        if path.is_file() and path.resolve().is_relative_to((_data_root() / safe_id / "files").resolve()):
            return path
    except (OSError, ValueError):
        return None
    return None


# ---------------------------------------------------------------------------
# Web search
# ---------------------------------------------------------------------------


def _clean_html(value: str) -> str:
    text = _TAG_RE.sub(" ", value or "")
    return _SPACE_RE.sub(" ", html_module.unescape(text)).strip()


async def _search_one(client: httpx.AsyncClient, query: str) -> List[Dict[str, str]]:
    from app.agent import websearch

    rows = await websearch.search(client, query, limit=8)
    return [
        {
            "title": row["title"],
            "url": row["url"],
            "snippet": row["snippet"],
            "engine": row["engine"],
        }
        for row in rows
    ]


async def _search_all(
    question: str, lang: str, country: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Run the curated site searches in parallel and return unique results."""
    queries = source_catalog.search_queries(question, lang, limit=8, country=country)
    headers = {"User-Agent": USER_AGENT, "Accept-Language": "fr,en;q=0.7,ar;q=0.6"}
    results: List[Dict[str, Any]] = []
    async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
        semaphore = asyncio.Semaphore(6)

        async def run(query: str, source_id: Optional[str]) -> None:
            async with semaphore:
                rows = await _search_one(client, query)
            for row in rows:
                entry = source_catalog.source_for_url(row["url"])
                results.append(
                    {
                        **row,
                        "query": query,
                        "source_id": source_id or (entry or {}).get("id") or "",
                        "domain": (entry or {}).get("domain")
                        or (urlparse(row["url"]).hostname or "").lower(),
                    }
                )

        await asyncio.gather(*(run(query, source_id) for query, source_id in queries))

    keywords = set(_keywords(question, limit=16))

    def relevance(row: Dict[str, Any]) -> float:
        text = f"{row.get('title') or ''} {row.get('snippet') or ''}".lower()
        hits = sum(1 for word in keywords if word and word in text)
        score = hits * 2.0
        if not hits:
            # A gazette PDF with no matching words is almost always the wrong
            # issue; keep it only as a last resort.
            score -= 1.5
        if row.get("official"):
            score += 1.2
        if row.get("curated"):
            score += 0.8
        # A foreign statute consolidation is never relevant to an Algerian
        # question, however well its snippet matches the words.
        if str(country or "DZ").strip().upper() in (
            "DZ",
            "DZA",
            "ALGERIA",
            "ALGÉRIE",
            "الجزائر",
        ) and legal_refs.is_foreign_code_url(str(row.get("url") or "")):
            score -= 6.0
        # Homepages and generic indexes are rarely the answer itself.
        path = urlparse(row.get("url") or "").path or "/"
        if path in ("", "/"):
            score -= 1.5
        return score

    # Prefer relevant results, deduplicate by URL, and diversify the domains so
    # one big gazette archive cannot fill the whole dossier.
    best: Dict[str, Dict[str, Any]] = {}
    for row in results:
        key = row["url"].split("#", 1)[0].rstrip("/")
        if not key or key in best:
            continue
        entry = source_catalog.source_for_url(row["url"])
        row["official"] = bool(entry and entry.get("official"))
        row["curated"] = bool(entry)
        best[key] = row

    ordered = sorted(best.values(), key=relevance, reverse=True)
    chosen: List[Dict[str, Any]] = []
    per_domain: Dict[str, int] = {}
    for row in ordered:
        domain = str(row.get("domain") or "")
        if per_domain.get(domain, 0) >= 3:
            continue
        per_domain[domain] = per_domain.get(domain, 0) + 1
        chosen.append(row)
        if len(chosen) >= MAX_RESULTS:
            break
    return chosen


# ---------------------------------------------------------------------------
# Safe download + extraction
# ---------------------------------------------------------------------------

_dns_cache: Dict[str, bool] = {}


def _is_public_ip(address: str) -> bool:
    import ipaddress

    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


async def _host_is_public(host: str) -> bool:
    host = (host or "").strip().strip("[]").lower().rstrip(".")
    if not host or host in ("localhost", "localhost.localdomain"):
        return False
    if host in _dns_cache:
        return _dns_cache[host]
    try:
        infos = await asyncio.to_thread(socket.getaddrinfo, host, 443, type=socket.SOCK_STREAM)
    except Exception:
        _dns_cache[host] = False
        return False
    addresses = {info[4][0] for info in infos if info and info[4]}
    allowed = bool(addresses) and all(_is_public_ip(address) for address in addresses)
    _dns_cache[host] = allowed
    return allowed


async def _safe_url(url: str) -> Optional[str]:
    try:
        parsed = urlparse(url)
    except Exception:
        return None
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return None
    if not await _host_is_public(parsed.hostname):
        return None
    return url


class _TextExtractor(HTMLParser):
    """Collect visible text from HTML without pulling in BeautifulSoup."""

    SKIP = {"script", "style", "noscript", "svg", "template", "iframe", "canvas", "form"}
    BLOCK = {
        "p", "div", "section", "article", "main", "header", "footer", "aside",
        "li", "tr", "br", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote",
        "table", "ul", "ol", "dd", "dt", "pre", "figure",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: List[str] = []
        self.title = ""
        self._skip = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in self.SKIP:
            self._skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        elif tag == "title":
            self._in_title = False
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._in_title and not self.title:
            self.title = data.strip()
        if self._skip:
            return
        text = data.strip()
        if text:
            self.parts.append(text + " ")

    def text(self) -> str:
        value = "".join(self.parts)
        value = _SPACE_RE.sub(" ", value)
        value = re.sub(r" *\n *", "\n", value)
        value = _LINES_RE.sub("\n\n", value)
        return value.strip()


def _decode(data: bytes, content_type: str) -> str:
    charset = "utf-8"
    match = re.search(r"charset=([\w-]+)", content_type or "", re.I)
    if match:
        charset = match.group(1)
    for encoding in (charset, "utf-8", "windows-1252", "latin-1"):
        try:
            return data.decode(encoding, errors="strict")
        except (LookupError, UnicodeDecodeError):
            continue
    return data.decode("utf-8", errors="replace")


def _extract_html_text(data: bytes, content_type: str) -> Tuple[str, str]:
    raw = _decode(data, content_type)
    parser = _TextExtractor()
    try:
        parser.feed(raw)
        parser.close()
    except Exception:
        pass
    text = parser.text()
    if len(text) < 120:
        # Some sites are almost pure JavaScript. The raw HTML still often has
        # the article in a JSON blob, so fall back to a loose text pass.
        fallback = _clean_html(raw)
        if len(fallback) > len(text):
            text = fallback
    return parser.title, text


def _extract_pdf_text(data: bytes) -> str:
    try:
        import fitz  # PyMuPDF

        document = fitz.open(stream=data, filetype="pdf")
        pages: List[str] = []
        for index, page in enumerate(document):
            if index >= 80:
                break
            pages.append(page.get_text("text") or "")
        document.close()
        return "\n\n".join(pages).strip()
    except Exception:
        pass
    try:
        import PyPDF2

        reader = PyPDF2.PdfReader(io.BytesIO(data))
        return "\n\n".join((page.extract_text() or "") for page in reader.pages[:80]).strip()
    except Exception:
        return ""


def _extract_docx_text(data: bytes) -> str:
    try:
        import docx

        document = docx.Document(io.BytesIO(data))
        parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        return "\n".join(parts)
    except Exception:
        return ""


def _extract_xlsx_text(data: bytes) -> str:
    try:
        import openpyxl

        workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        lines: List[str] = []
        for sheet in workbook.worksheets[:8]:
            lines.append(f"Feuille: {sheet.title}")
            for index, row in enumerate(sheet.iter_rows(values_only=True)):
                if index >= 400:
                    break
                values = [str(value) for value in row if value not in (None, "")]
                if values:
                    lines.append(" | ".join(values))
        workbook.close()
        return "\n".join(lines)
    except Exception:
        return ""


def _extract_image_text(data: bytes) -> str:
    try:
        import pytesseract
        from PIL import Image

        if settings.TESSERACT_PATH:
            pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_PATH
        image = Image.open(io.BytesIO(data))
        for lang in ("ara+fra+eng", "fra+eng", "eng"):
            try:
                text = pytesseract.image_to_string(image, lang=lang)
                if text and text.strip():
                    return text.strip()
            except Exception:
                continue
    except Exception:
        pass
    return ""


def _safe_filename(url: str, content_type: str, fallback: str) -> str:
    parsed = urlparse(url)
    name = os.path.basename(unquote(parsed.path or "")).strip()
    name = re.sub(r"[^\w.\-\u0600-\u06ff]+", "-", name).strip("-._")
    if not name:
        name = f"page-{fallback}"
    if "." not in name:
        extension = mimetypes.guess_extension((content_type or "").split(";")[0]) or ".bin"
        name += extension
    if len(name) > 90:
        stem, dot, ext = name.rpartition(".")
        name = (stem[:70] + dot + ext) if dot else name[:80]
    return name


def _kind_for(content_type: str, filename: str) -> str:
    mime = (content_type or "").split(";")[0].strip().lower()
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if mime == "application/pdf" or ext == "pdf":
        return "pdf"
    if ext in ("docx", "doc"):
        return "docx"
    if ext in ("xlsx", "xls"):
        return "xlsx"
    if mime.startswith("image/") or ext in ("png", "jpg", "jpeg", "webp", "tif", "tiff", "bmp"):
        return "image"
    if mime in TEXT_MIMES or ext in ("html", "htm", "txt", "csv", "json", "xml", "md"):
        return "text"
    return "file"


def _extract_for(kind: str, data: bytes, content_type: str, filename: str) -> Tuple[str, str]:
    if kind == "pdf":
        return filename, _extract_pdf_text(data)
    if kind == "docx":
        return filename, _extract_docx_text(data)
    if kind == "xlsx":
        return filename, _extract_xlsx_text(data)
    if kind == "image":
        return filename, _extract_image_text(data)
    if kind == "text":
        mime = (content_type or "").lower()
        if "html" in mime or filename.lower().endswith((".html", ".htm")):
            title, text = _extract_html_text(data, content_type)
            return title or filename, text
        return filename, _decode(data, content_type)
    return filename, ""


def _normalise_text(text: str, title: str = "") -> str:
    value = str(text or "")
    value = value.replace("\x00", " ")
    value = re.sub(r"[ \t\u00a0]+", " ", value)
    value = re.sub(r"\n[ \t]+", "\n", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    # Drop navigation-sized fragments that make the dossier noisy.
    lines = [line.strip() for line in value.splitlines()]
    keep = [line for line in lines if len(line) >= 3]
    value = "\n".join(keep).strip()
    if title and title.lower() not in value[:400].lower():
        value = f"{title}\n\n{value}"
    return value[:MAX_EXTRACT_CHARS]


def _trim(text: str, limit: int) -> str:
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(value) <= limit:
        return value
    cut = value[:limit]
    for stop in (". ", "! ", "? ", "؛ ", "۔ "):
        index = cut.rfind(stop)
        if index > limit * 0.55:
            return cut[: index + 1]
    return cut.rstrip() + "…"


async def _download(
    client: httpx.AsyncClient,
    row: Dict[str, Any],
    folder: Path,
    index: int,
    budget: Dict[str, int],
) -> Optional[Dict[str, Any]]:
    url = str(row.get("url") or "")
    safe = await _safe_url(url)
    if not safe:
        return None
    try:
        async with client.stream(
            "GET",
            safe,
            timeout=HTML_TIMEOUT,
            headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
        ) as response:
            if response.status_code >= 400:
                return None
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
        return None
    if not data:
        return None
    if budget["bytes"] + len(data) > MAX_TOTAL_BYTES:
        return None
    budget["bytes"] += len(data)

    filename = _safe_filename(final_url, content_type, str(index))
    kind = _kind_for(content_type, filename)
    title, text = _extract_for(kind, data, content_type, filename)
    text = _normalise_text(text, str(row.get("title") or title))
    # A page with no readable text at all (empty shell, blocked page) is not
    # worth keeping: it adds noise to the dossier and to the model prompt.
    if not text and kind in ("text", "pdf", "docx", "xlsx", "image"):
        return None

    files_dir = folder / "files"
    files_dir.mkdir(parents=True, exist_ok=True)
    stored = filename
    counter = 1
    while (files_dir / stored).exists():
        stem, dot, ext = filename.rpartition(".")
        stored = f"{stem}-{counter}.{ext}" if dot else f"{filename}-{counter}"
        counter += 1
    try:
        (files_dir / stored).write_bytes(data)
        (files_dir / f"{stored}.txt").write_text(text, encoding="utf-8")
    except OSError:
        pass

    entry = source_catalog.source_for_url(final_url)
    domain = (entry or {}).get("domain") or (urlparse(final_url).hostname or "").lower()
    return {
        "url": final_url,
        "requested_url": url,
        "title": str(row.get("title") or title or final_url)[:300],
        "snippet": str(row.get("snippet") or ""),
        "domain": domain,
        "source_id": (entry or {}).get("id") or row.get("source_id") or "",
        "source_name": source_catalog.name_for(entry, "en") if entry else domain,
        "category": (entry or {}).get("category") or "web",
        "official": bool(entry and entry.get("official")),
        "curated": bool(entry),
        "kind": kind,
        "content_type": (content_type or "").split(";")[0],
        "size": len(data),
        "chars": len(text),
        "file": stored,
        "excerpt": _trim(text, 2400),
        "text": text,
        "order": index,
        "fetched_at": _now(),
    }


# ---------------------------------------------------------------------------
# Analysis and answer writing
# ---------------------------------------------------------------------------

_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "was", "were", "are",
    "les", "des", "une", "dans", "pour", "avec", "que", "qui", "pas", "sur",
    "est", "sont", "aux", "par", "plus", "ont", "son", "ses", "leur",
    "في", "من", "على", "إلى", "عن", "مع", "هذا", "هذه", "التي", "الذي", "أن",
    "كان", "كانت", "أو", "ثم", "قد", "ما", "هو", "هي",
}


def _keywords(text: str, limit: int = 14) -> List[str]:
    words = re.findall(r"[\w\u0600-\u06ff]{4,}", str(text or "").lower())
    counts: Dict[str, int] = {}
    for word in words:
        if word in _STOPWORDS or word.isdigit():
            continue
        counts[word] = counts.get(word, 0) + 1
    ordered = sorted(counts.items(), key=lambda pair: (-pair[1], -len(pair[0])))
    return [word for word, _count in ordered[:limit]]


def _sentences(text: str, limit: int = 40) -> List[str]:
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    parts = re.split(r"(?<=[.!?؟۔])\s+", value)
    result: List[str] = []
    for part in parts:
        part = part.strip(" -–—•\t")
        if 20 <= len(part) <= 700:
            result.append(part)
        if len(result) >= limit:
            break
    return result


def _key_points(question: str, sources: Sequence[Dict[str, Any]], lang: str, limit: int = 7) -> List[str]:
    keywords = {word for word in _keywords(question, 20) if len(word) >= 4}
    scored: List[Tuple[float, str]] = []
    legal_markers = (
        "loi", "décret", "decret", "article", "code", "tribunal", "cour", "juge",
        "avocat", "notaire", "procédure", "procedure", "délai", "delai", "sanction",
        "قانون", "مرسوم", "قرار", "مادة", "محكمة", "قاضي", "محام", "موثق",
        "إجراء", "أجل", "عقوبة", "حق", "التزام", "عقد",
    )
    seen = set()
    for source in sources:
        for sentence in _sentences(source.get("text") or ""):
            folded = sentence.lower()
            if folded in seen:
                continue
            seen.add(folded)
            overlap = sum(1 for word in keywords if word in folded)
            # Gazette tables of contents and page headers dominate long PDFs and
            # say nothing about the question. Skip them.
            if folded.startswith(("sommaire", "summary", "index", "فهرس")):
                continue
            if "sommaire" in folded or folded.count("·") >= 2 or folded.endswith("..."):
                continue
            if re.match(r"^journal officiel de la r[ée]publique alg[ée]rienne\s+n", folded):
                continue
            letters = [char for char in sentence if char.isalpha()]
            if letters and sum(1 for char in letters if char.isupper()) / len(letters) > 0.55:
                continue
            score = float(overlap) * 2.5
            if overlap:
                score += 1.0
            else:
                # A sentence without any question word is only useful as filler.
                score += 0.2
            if any(marker in folded for marker in legal_markers):
                score += 0.8
            if len(sentence) > 120:
                score += 0.3
            # A point taken from an official Algerian text is worth more than
            # the same idea on a foreign blog; curated legal sites sit between.
            if overlap and source.get("official"):
                score += 1.2
            elif overlap and source.get("curated"):
                score += 0.4
            elif not overlap and not source.get("curated"):
                score -= 0.5
            if overlap and re.search(r"\b(article|art\.|المادة|loi n|décret|مرسوم)\b", folded):
                score += 1.0
            scored.append((score, sentence))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    points: List[str] = []
    used = set()
    for score, sentence in scored:
        # Once there are enough on-topic sentences, do not pad the list with
        # random gazette text.
        if len(points) >= 3 and score < 2.0:
            break
        key = sentence[:80].lower()
        if key in used:
            continue
        used.add(key)
        points.append(sentence)
        if len(points) >= limit:
            break
    return points


_COPY = {
    "ar": {
        "answer": "الإجابة",
        "points": "النقاط الأساسية",
        "analysis": "تحليل المفصل",
        "per_source": "ما تقوله المصادر",
        "references": "المصادر والملفات",
        "intro": "اعتمدت البحث على {count} مصدرًا، منها {official} مصدرًا رسميًا.",
        "offline": "تعذّر الوصول إلى شبكة الإنترنت أو لم تُعثر على صفحات مطابقة. هذه إجابة تحليلية مبنية على ما هو متاح محليًا.",
        "empty": "لم أتمكن من تنزيل صفحات مطابقة. جرّب صياغة أخرى أو اذكر اسم القانون أو المادة.",
        "downloaded": "الملفات التي تم تنزيلها",
        "official_tag": "رسمي",
        "read_more": "المصدر",
        "key": "خلاصة",
        "no_text": "لا يوجد نص قابل للقراءة في هذه الصفحة.",
    },
    "fr": {
        "answer": "Réponse",
        "points": "Points clés",
        "analysis": "Analyse détaillée",
        "per_source": "Ce que disent les sources",
        "references": "Sources et documents",
        "intro": "Recherche fondée sur {count} sources, dont {official} officielles.",
        "offline": "L'internet est indisponible ou aucune page correspondante n'a été trouvée. Cette réponse s'appuie sur ce qui est disponible localement.",
        "empty": "Aucune page correspondante n'a pu être téléchargée. Reformulez la question ou précisez la loi ou l'article.",
        "downloaded": "Documents téléchargés",
        "official_tag": "officiel",
        "read_more": "Source",
        "key": "À retenir",
        "no_text": "Aucun texte lisible sur cette page.",
    },
    "en": {
        "answer": "Answer",
        "points": "Key points",
        "analysis": "Detailed analysis",
        "per_source": "What the sources say",
        "references": "Sources and documents",
        "intro": "Research based on {count} sources, including {official} official ones.",
        "offline": "The internet is unreachable or no matching page was found. This answer is built from what is available locally.",
        "empty": "No matching page could be downloaded. Try rephrasing the question or naming the law or article.",
        "downloaded": "Downloaded documents",
        "official_tag": "official",
        "read_more": "Source",
        "key": "In short",
        "no_text": "No readable text on this page.",
    },
}


def _source_label(source: Dict[str, Any], lang: str) -> str:
    if source.get("member"):
        return {
            "ar": "مصدر قدّمه المستخدم",
            "fr": "Source fournie",
            "en": "Member-provided source",
        }.get(lang, "Member-provided source")
    entry = source_catalog.source_for_domain(source.get("domain") or "")
    if entry:
        return source_catalog.name_for(entry, lang)
    return str(source.get("source_name") or source.get("domain") or "")


def _relevant_text(
    question: str,
    text: str,
    limit: int = 2200,
    max_lines: int = 8,
    allow_fallback: bool = True,
) -> str:
    """Pick the sentences of ``text`` that actually mention the question.

    The beginning of a gazette PDF is a cover page, so sending the first N
    characters to the model (or to the dossier) often hides the useful part.
    """
    keywords = {word for word in _keywords(question, 18) if len(word) >= 4}
    scored: List[Tuple[int, int, str]] = []
    for index, sentence in enumerate(_sentences(text, 300)):
        folded = sentence.lower()
        if folded.startswith(("sommaire", "summary", "index", "فهرس")):
            continue
        letters = [char for char in sentence if char.isalpha()]
        if letters and sum(1 for char in letters if char.isupper()) / len(letters) > 0.55:
            continue
        hits = sum(1 for word in keywords if word in folded)
        if hits:
            scored.append((hits, -index, sentence))
    if not scored:
        return _trim(text, limit) if allow_fallback else ""
    scored.sort(reverse=True)
    picked: List[str] = []
    for _hits, _order, sentence in scored[:max_lines]:
        if sentence not in picked:
            picked.append(sentence)
    return _trim(" ".join(picked), limit)


def _extractive_answer(
    question: str,
    lang: str,
    dossiers: Sequence[Dict[str, Any]],
    points: Sequence[str],
) -> str:
    copy = _COPY[lang]
    official = sum(1 for source in dossiers if source.get("official"))
    lines: List[str] = []
    if dossiers:
        lines.append(copy["intro"].format(count=len(dossiers), official=official))
    else:
        lines.append(copy["offline"])
    if points:
        lines.append("")
        lines.append(f"### {copy['points']}")
        for point in points[:6]:
            lines.append(f"- {point}")
    if dossiers:
        lines.append("")
        lines.append(f"### {copy['per_source']}")
        for fallback_index, source in enumerate(dossiers, start=1):
            index = int(source.get("index") or fallback_index)
            label = _source_label(source, lang)
            tag = f" ({copy['official_tag']})" if source.get("official") else ""
            lines.append(f"**{index}. {label}{tag} — {source.get('title') or source.get('url')}**")
            excerpt = _relevant_text(
                question,
                source.get("text") or source.get("excerpt") or "",
                limit=900,
                max_lines=3,
            )
            if excerpt:
                lines.append(excerpt)
            lines.append(f"[{index}]({source.get('url')})")
            lines.append("")
    return "\n".join(lines).strip()


def _research_prompt(
    question: str,
    lang: str,
    dossiers: Sequence[Dict[str, Any]],
    jurisdiction: Optional[Dict[str, Any]] = None,
) -> Tuple[str, str]:
    language_name = {"ar": "Arabic", "fr": "French", "en": "English"}[lang]
    scope = ""
    if jurisdiction:
        name = jurisdiction.get("name") or "Algeria"
        if jurisdiction.get("curated"):
            scope = (
                f"The law in scope is {name}. Answer under {name} law unless the question "
                "names another country, in which case answer for that country and say so.\n"
            )
        else:
            scope = (
                f"The law in scope is {name}. Ostade's curated base covers Algeria only, so "
                f"use only the downloaded sources about {name} and state plainly what could "
                f"not be verified for {name}. Never cite an Algerian text, article or "
                "journal for this question.\n"
            )
    system = (
        "You are Ostade, a rigorous legal researcher. You are given "
        "extracts downloaded from official and reference websites. Write the "
        "final research dossier in " + language_name + ".\n"
        + scope
        + "Rules:\n"
        "- Answer the member's question directly and in depth; do not give a short summary.\n"
        "- A source marked verified statute is the exact article of the code the member "
        "cited, taken from a consolidated text. Lead with it, quote its operative words, "
        "and explain them. Never replace it with foreign law (such as the US UCC) and "
        "never invent an article number or wording.\n"
        "- Some extracts are marked member-provided. They are the member's own sources: "
        "use them first, and do not replace them with a general web search.\n"
        "- Use only the provided extracts; never invent an article, date or figure.\n"
        "- Cite evidence inline with [1], [2] matching the source numbers.\n"
        "- Structure the answer with short Markdown headings: answer, practical steps, "
        "conditions, deadlines, exceptions, and points to verify.\n"
        "- Name the governing text (law, decree, article) whenever the extract names it.\n"
        "- If the extracts do not settle a point, say so plainly.\n"
        "- Do not put URLs in the body; the interface lists the sources separately.\n"
        "- End with a one-sentence reminder to verify the consolidated Official Journal text.\n"
    )
    blocks: List[str] = []
    used = 0
    for fallback_index, source in enumerate(dossiers, start=1):
        index = int(source.get("index") or fallback_index)
        label = _source_label(source, lang)
        kind = (
            "member-provided"
            if source.get("member")
            else (
                "verified statute"
                if source.get("statute")
                else ("official" if source.get("official") else "reference")
            )
        )
        body = str(source.get("model_excerpt") or "").strip()
        if not body:
            body = _relevant_text(
                question,
                source.get("text") or source.get("excerpt") or "",
                3800,
                14,
                allow_fallback=False,
            )
        if not body:
            continue
        source_label = (
            f"[{index}] Member-provided excerpt ({kind})"
            if source.get("member")
            else f"[{index}] {label} ({kind}) — {source.get('title') or ''}"
        )
        block = f"{source_label}\n{body}"
        if used + len(block) > MAX_PROMPT_CHARS:
            break
        used += len(block)
        blocks.append(block)
    user = (
        f"Member's question:\n{question}\n\n"
        "Downloaded extracts (numbered; use these numbers in citations):\n\n"
        + "\n\n---\n\n".join(blocks)
    )
    return system, user


async def _synthesize(
    question: str,
    lang: str,
    dossiers: Sequence[Dict[str, Any]],
    agent: Optional[Dict[str, Any]],
    on_token,
    jurisdiction: Optional[Dict[str, Any]] = None,
) -> Tuple[str, str, str, Optional[str]]:
    """Ask the configured model for the final dossier.

    Returns ``(text, provider, model, error)``; text is empty when synthesis
    fails or no model is ready.
    """
    try:
        from app.agent.engine import (
            _ask_claude,
            _ask_gemini,
            _ask_openai,
            _clean_llm_text,
            _provider_failure,
        )
        from app.agent.providers import resolve_provider
    except Exception:
        return "", "", "", None
    config = resolve_provider(agent)
    if not config.ready:
        error = (
            f"{config.label} is not configured. Add a valid API key in AI provider settings."
            if config.group == "cloud"
            else None
        )
        return "", config.provider, config.model, error
    prompt_question = member_sources.question_without_sources(question)
    if not prompt_question:
        prompt_question = {
            "ar": "حلّل المقتطفات ذات الصلة من المصادر المقدّمة.",
            "fr": "Analysez les extraits pertinents des sources fournies.",
            "en": "Analyze the relevant supplied source excerpts.",
        }[lang]
    relevant_dossiers: List[Dict[str, Any]] = []
    for source in dossiers:
        text = str(source.get("text") or source.get("excerpt") or "")
        excerpt = (
            _trim(text, 3_800)
            if source.get("statute")
            else _relevant_text(
                prompt_question, text, 3_800, 14, allow_fallback=False
            )
        )
        if excerpt:
            entry = dict(source)
            entry["model_excerpt"] = excerpt
            relevant_dossiers.append(entry)
    if not relevant_dossiers:
        return (
            "",
            config.provider,
            config.model,
            "No relevant source text was retrieved; the dossier remains source-only.",
        )
    system, user = _research_prompt(
        prompt_question, lang, relevant_dossiers, jurisdiction
    )
    turns = [{"role": "user", "content": user}]
    try:
        if config.kind == "gemini":
            text, error = await _ask_gemini(config, system, turns, True, on_token)
        elif config.kind == "claude":
            text, error = await _ask_claude(config, system, turns, True, on_token)
        else:
            text, error = await _ask_openai(config, system, turns, True, on_token)
    except Exception as failure:
        return "", config.provider, config.model, _provider_failure(config, failure)
    if error:
        return "", config.provider, config.model, error
    text = _clean_llm_text(text)
    if len(text) < 80:
        return (
            "",
            config.provider,
            config.model,
            f"{config.label} returned no usable research answer.",
        )
    return text, config.provider, config.model, None


async def _local_fallback_answer(question: str, lang: str) -> str:
    """Use the curated law base when the internet and every model are down."""
    try:
        from app.agent.engine import local_answer

        result = local_answer(question, lang)
        answer = str(result.get("answer") or "").strip()
        if answer:
            return answer
    except Exception:
        pass
    return ""


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

Emit = Callable[[Dict[str, Any]], Awaitable[None]]


def _new_id() -> str:
    stamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    return f"{stamp}-{hashlib.sha1(str(time.time_ns()).encode()).hexdigest()[:6]}"


async def run_research(
    question: str,
    language: Optional[str] = None,
    agent: Optional[Dict[str, Any]] = None,
    emit: Optional[Emit] = None,
    country: Optional[str] = None,
) -> Dict[str, Any]:
    """Run the full pipeline and return the saved dossier.

    ``emit`` receives small dictionaries (``type`` plus payload) suitable for
    SSE. It is optional: the function also works as a plain coroutine.
    """
    raw_question = str(question or "").strip()
    asked = re.sub(r"\s+", " ", raw_question).strip()
    lang = _lang(language)
    jurisdiction = jur.resolve(country, asked)

    async def send(_type: str, **fields: Any) -> None:
        if emit is None:
            return
        try:
            await emit({"type": _type, **fields})
        except Exception:
            pass

    dossier_id = _new_id()
    root = _data_root()
    folder = root / dossier_id
    folder.mkdir(parents=True, exist_ok=True)

    await send("status", step="planning", message="planning")

    # 0. Read the links or text the member pasted. Deep research must not
    # ignore them and search only the open web.
    provided = await member_sources.from_message(raw_question, lang)
    provided_urls = {
        str(item.get("url") or "").split("#", 1)[0].rstrip("/")
        for item in provided
        if item.get("url")
    }
    search_text = member_sources.question_without_sources(asked).strip()

    # 0b. An exact citation is resolved from the consolidated code itself. This
    # is the primary source of the dossier and it works offline.
    statute = None
    if not provided and jurisdiction["curated"]:
        statute = await legal_refs.lookup(
            asked, lang, country=jurisdiction["code"]
        )

    # 1. Search.
    await send("status", step="searching", message="searching")
    if statute:
        # The exact article is already in hand; a broad search adds foreign
        # codes and gazette noise, so the dossier stays on the provision.
        results = []
    elif search_text:
        try:
            results = await asyncio.wait_for(
                _search_all(search_text, lang, country=jurisdiction["code"]),
                timeout=48,
            )
        except Exception:
            results = []
    else:
        results = []
    if provided_urls:
        results = [
            row
            for row in results
            if str(row.get("url") or "").split("#", 1)[0].rstrip("/")
            not in provided_urls
        ]
    curated = sum(1 for row in results if row.get("curated"))
    search_rows = [
        {
            "title": row.get("title"),
            "url": row.get("url"),
            "domain": row.get("domain"),
            "official": bool(row.get("official")),
            "curated": bool(row.get("curated")),
        }
        for row in results[:MAX_RESULTS]
    ]
    if statute:
        preview = legal_refs.as_source(statute, lang)
        search_rows.insert(
            0,
            {
                "title": preview.get("title"),
                "url": preview.get("url"),
                "domain": preview.get("domain"),
                "official": bool(preview.get("official")),
                "curated": True,
            },
        )
    await send(
        "search",
        count=len(results) + (1 if statute else 0),
        curated=curated + (1 if statute else 0),
        provided=len(provided),
        results=search_rows,
    )

    # 2. Download and extract.
    dossiers: List[Dict[str, Any]] = []
    for item in provided:
        entry = dict(item)
        url = str(entry.get("url") or "")
        host = (urlparse(url).hostname or "").lower() if url else ""
        entry["domain"] = entry.get("domain") or host or "member"
        entry["source_name"] = entry.get("source") or entry["domain"]
        entry["member"] = True
        entry["official"] = False
        entry["curated"] = False
        entry["category"] = "member"
        entry["snippet"] = ""
        entry["source_id"] = ""
        entry["content_type"] = ""
        entry["size"] = int(entry.get("size") or 0)
        entry["file"] = ""
        entry["excerpt"] = _trim(str(entry.get("text") or ""), 2400)
        entry["order"] = 0
        entry["fetched_at"] = entry.get("fetched_at") or _now()
        dossiers.append(entry)
        await send(
            "source",
            index=len(dossiers),
            title=entry.get("title") or url or entry["domain"],
            url=url,
            domain=entry["domain"],
            official=False,
            chars=int(entry.get("chars") or len(str(entry.get("text") or ""))),
            kind=entry.get("kind") or "text",
            member=True,
        )

    await send(
        "status",
        step="fetching",
        message="fetching",
        count=min(len(provided) + len(results), MAX_PAGES),
    )
    budget = {"bytes": 0}
    headers = {"User-Agent": USER_AGENT, "Accept-Language": "fr,en;q=0.7,ar;q=0.6"}
    async with httpx.AsyncClient(headers=headers, follow_redirects=True, max_redirects=4) as client:
        semaphore = asyncio.Semaphore(FETCH_CONCURRENCY)
        tasks = []

        async def worker(row: Dict[str, Any], index: int) -> None:
            async with semaphore:
                entry = await _download(client, row, folder, index, budget)
            if entry:
                dossiers.append(entry)
                await send(
                    "source",
                    index=len(dossiers),
                    title=entry["title"],
                    url=entry["url"],
                    domain=entry["domain"],
                    official=entry["official"],
                    chars=entry["chars"],
                    kind=entry["kind"],
                )

        remaining = max(0, MAX_PAGES - len(dossiers))
        for index, row in enumerate(results[:remaining], start=len(dossiers) + 1):
            tasks.append(asyncio.create_task(worker(row, index)))
        if tasks:
            await asyncio.gather(*tasks)

    if statute:
        # The verified article is the first and governing source.
        dossiers.insert(0, legal_refs.as_source(statute, lang))
        await send(
            "source",
            index=1,
            title=legal_refs.as_source(statute, lang).get("title"),
            url=statute["url"],
            domain="",
            official=bool(statute["code"]["official"]),
            chars=len(statute["article"]["text"]),
            kind="text",
            statute=True,
        )

    dossiers.sort(
        key=lambda item: (
            0
            if item.get("statute")
            else (
                1
                if item.get("member")
                else (
                    2
                    if item.get("official")
                    else (3 if item.get("curated") else 4)
                )
            ),
            int(item.get("order") or 99),
        )
    )
    # Keep the member's own sources first, then official and curated pages.
    dossiers = dossiers[:MAX_PAGES]
    for index, source in enumerate(dossiers, start=1):
        source["index"] = index

    # 3. Deterministic analysis always runs, so the dossier is useful offline.
    points = _key_points(asked, dossiers, lang)
    if statute:
        points = legal_refs.key_points(statute, lang, limit=10) + points
    fallback = (
        legal_refs.compose(statute, lang)["answer"]
        if statute
        else _extractive_answer(asked, lang, dossiers, points)
    )
    if not dossiers:
        local = await _local_fallback_answer(asked, lang)
        if local:
            fallback = local

    # 4. Model synthesis (streamed when supported).
    await send("status", step="analyzing", message="analyzing", sources=len(dossiers))
    async def on_token(piece: str) -> None:
        if not piece:
            return
        await send("token", text=piece)

    synthesised, provider, model, model_error = await _synthesize(
        asked, lang, dossiers, agent, on_token, jurisdiction
    )
    answer = synthesised or fallback
    if not answer:
        answer = _COPY[lang]["empty"]
    notice = jur.answer_notice(jurisdiction, lang, provided=bool(provided))
    if notice:
        answer = f"{notice}\n\n{answer}".strip()

    citations: List[Dict[str, Any]] = []
    files: List[Dict[str, Any]] = []
    for index, source in enumerate(dossiers, start=1):
        label = _source_label(source, lang)
        citations.append(
            {
                "id": f"research-{index}",
                "title": source.get("title") or source.get("url"),
                "source": label,
                "url": source.get("url"),
                "official": bool(source.get("official")),
            }
        )
        if source.get("file"):
            files.append(
                {
                    "name": source["file"],
                    "title": source.get("title") or source["file"],
                    "url": f"/api/agent/research/{dossier_id}/files/{quote(source['file'])}",
                    "size": source.get("size") or 0,
                    "kind": source.get("kind") or "file",
                    "source": label,
                }
            )
        source.pop("text", None)

    stats = {
        "searched": len(results) + (1 if statute else 0),
        "provided": len(provided),
        "downloaded": len(dossiers),
        "official": sum(1 for source in dossiers if source.get("official")),
        "chars": sum(int(source.get("chars") or 0) for source in dossiers),
        "bytes": budget["bytes"],
        "statute": 1 if statute else 0,
    }
    engine = (
        "model"
        if synthesised
        else ("statute" if statute else ("lawbase" if not dossiers else "extractive"))
    )

    dossier: Dict[str, Any] = {
        "id": dossier_id,
        "question": asked,
        "language": lang,
        "jurisdiction": jurisdiction,
        "created_at": _now(),
        "engine": engine,
        "provider": provider,
        "model": model,
        "answer": answer,
        "speech": plain_speech(answer, lang, limit=2400),
        "key_points": points[:8],
        "sources": dossiers,
        "citations": citations,
        "files": files,
        "stats": stats,
        "search_results": results[:MAX_RESULTS],
    }
    if model_error:
        dossier["model_error"] = model_error
    save_dossier(dossier)
    await send("final", result=dossier)
    return dossier


async def stream_research(
    question: str,
    language: Optional[str] = None,
    agent: Optional[Dict[str, Any]] = None,
    country: Optional[str] = None,
) -> AsyncIterator[Dict[str, Any]]:
    """Yield the same events that :func:`run_research` emits."""
    queue: asyncio.Queue = asyncio.Queue()
    done = object()

    async def emit(event: Dict[str, Any]) -> None:
        await queue.put(event)

    async def produce() -> None:
        try:
            await run_research(question, language, agent, emit, country=country)
        except Exception as error:
            await queue.put({"type": "error", "detail": str(error)})
        finally:
            await queue.put(done)

    task = asyncio.create_task(produce())
    try:
        while True:
            event = await queue.get()
            if event is done:
                break
            yield event
    finally:
        if not task.done():
            task.cancel()
            try:
                await task
            except BaseException:
                pass
