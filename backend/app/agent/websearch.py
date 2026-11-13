"""Key-free web search used by Ostade.

DuckDuckGo's HTML endpoint is the first choice, but it increasingly answers
with a 202 anti-bot page instead of results. Yahoo's HTML results are a stable
fallback, so the helper tries DuckDuckGo and then Yahoo and returns a uniform
``{"title", "url", "snippet", "engine"}`` list.

The helper is deliberately small and standard-library only: it parses the two
result pages with regular expressions and decodes the redirect wrappers each
engine uses. Callers pass an existing ``httpx.AsyncClient`` so the research
pipeline can reuse one connection pool.
"""

from __future__ import annotations

import base64
import html
import re
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, unquote, urlparse

import httpx

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/121.0 Safari/537.36"
)
ACCEPT_LANGUAGE = "fr-FR,fr;q=0.9,en;q=0.8,ar;q=0.7"

_DDG_RESULT_RE = re.compile(
    r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
_DDG_SNIPPET_RE = re.compile(
    r'class="result__snippet"[^>]*>(.*?)</(?:a|div)>', re.IGNORECASE | re.DOTALL
)
_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"\s+")

_SKIP_HOSTS = (
    "duckduckgo.com",
    "yahoo.com",
    "bing.com",
    "search.yahoo.com",
    "r.search.yahoo.com",
)


def _clean(value: str, limit: int = 600) -> str:
    text = _TAG_RE.sub(" ", str(value or ""))
    text = _SPACE_RE.sub(" ", html.unescape(text)).strip()
    return text[:limit]


def _host(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").lower()
    except Exception:
        return ""


def _skip(url: str) -> bool:
    if not url.startswith(("http://", "https://")):
        return True
    host = _host(url)
    return any(host == item or host.endswith("." + item) for item in _SKIP_HOSTS)


def _ddg_target(href: str) -> str:
    try:
        parsed = urlparse(href)
        values = parse_qs(parsed.query).get("uddg")
        if values:
            return unquote(values[0])
    except Exception:
        pass
    if href.startswith("//"):
        return "https:" + href
    return href


def _bing_target(href: str) -> str:
    """Bing wraps links as ``/ck/a?...&u=a1<base64url>``."""
    match = re.search(r"[?&]u=a1([A-Za-z0-9_-]+)", href)
    if not match:
        return href
    raw = match.group(1)
    raw += "=" * (-len(raw) % 4)
    try:
        return base64.urlsafe_b64decode(raw).decode("utf-8", "replace")
    except Exception:
        return href


def _yahoo_target(href: str) -> str:
    """Yahoo wraps links as ``.../RU=<urlencoded target>/RK=...``."""
    match = re.search(r"/RU=([^/]+)/", href)
    if match:
        return unquote(match.group(1))
    return href


async def _duckduckgo(
    client: httpx.AsyncClient, query: str, limit: int
) -> List[Dict[str, Any]]:
    try:
        response = await client.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query},
            timeout=7.0,
        )
    except Exception:
        return []
    if response.status_code >= 400:
        return []
    page = response.text
    titles = _DDG_RESULT_RE.findall(page)
    snippets = _DDG_SNIPPET_RE.findall(page)
    rows: List[Dict[str, Any]] = []
    for index, (href, raw_title) in enumerate(titles[: max(limit * 2, 6)]):
        url = _ddg_target(href)
        title = _clean(raw_title, 240)
        snippet = _clean(snippets[index], 600) if index < len(snippets) else ""
        if not title or _skip(url):
            continue
        rows.append(
            {"title": title, "url": url, "snippet": snippet, "engine": "DuckDuckGo"}
        )
        if len(rows) >= limit:
            break
    return rows


async def _yahoo(
    client: httpx.AsyncClient, query: str, limit: int
) -> List[Dict[str, Any]]:
    try:
        response = await client.get(
            "https://search.yahoo.com/search",
            params={"p": query},
            timeout=9.0,
        )
    except Exception:
        return []
    if response.status_code >= 400:
        return []
    page = response.text
    chunks = page.split('<div class="compTitle')[1:]
    rows: List[Dict[str, Any]] = []
    for chunk in chunks:
        anchor = re.search(r'<a[^>]+href="([^"]+)"', chunk)
        if not anchor:
            continue
        url = _yahoo_target(html.unescape(anchor.group(1)))
        heading = re.search(r"<h3[^>]*>([\s\S]*?)</h3>", chunk)
        title = _clean(heading.group(1), 240) if heading else ""
        body = re.search(r'<div class="compText[^"]*"[^>]*>([\s\S]*?)</div>', chunk)
        snippet = _clean(body.group(1), 600) if body else ""
        if not title or not snippet or _skip(url):
            continue
        rows.append(
            {"title": title, "url": url, "snippet": snippet, "engine": "Yahoo"}
        )
        if len(rows) >= limit:
            break
    return rows


async def _bing(
    client: httpx.AsyncClient, query: str, limit: int
) -> List[Dict[str, Any]]:
    try:
        response = await client.get(
            "https://www.bing.com/search",
            params={"q": query, "setlang": "fr"},
            timeout=9.0,
        )
    except Exception:
        return []
    if response.status_code >= 400:
        return []
    rows: List[Dict[str, Any]] = []
    for block in re.findall(r'<li class="b_algo"[\s\S]*?</li>', response.text):
        anchor = re.search(
            r"<h2[^>]*>\s*<a[^>]+href=\"([^\"]+)\"[^>]*>([\s\S]*?)</a>", block
        )
        if not anchor:
            continue
        url = _bing_target(html.unescape(anchor.group(1)))
        title = _clean(anchor.group(2), 240)
        body = re.search(r"<p[^>]*>([\s\S]*?)</p>", block)
        snippet = _clean(body.group(1), 600) if body else ""
        if not title or _skip(url):
            continue
        rows.append({"title": title, "url": url, "snippet": snippet, "engine": "Bing"})
        if len(rows) >= limit:
            break
    return rows


async def search(
    client: Optional[httpx.AsyncClient],
    query: str,
    limit: int = 8,
    passphrase: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Return web results for ``query`` using the first engine that answers.

    ``passphrase`` is unused; it exists so callers can keep passing a client
    created with their own headers without changing the signature elsewhere.
    """
    text = re.sub(r"\s+", " ", str(query or "")).strip()
    if not text:
        return []
    close = False
    if client is None:
        client = httpx.AsyncClient(
            headers={
                "User-Agent": USER_AGENT,
                "Accept-Language": ACCEPT_LANGUAGE,
                "Accept": "text/html,application/xhtml+xml",
            },
            follow_redirects=True,
        )
        close = True
    try:
        for engine in (_duckduckgo, _yahoo, _bing):
            rows = await engine(client, text, limit)
            if rows:
                return rows
        return []
    finally:
        if close:
            await client.aclose()
