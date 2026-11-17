"""Build Ostade's bundled Algerian-law corpus from Kanonix sitemap-listed texts.

Kanonix's robots.txt opens every sitemap-listed text to assistants that cite it,
and refuses bulk crawling of filtered/list/search endpoints.  This tool therefore:

  * reads only https://kanonix.app/sitemaps/*.xml;
  * fetches only document pages that are listed there;
  * identifies the article-bearing laws from articles.xml (36 laws x 2 languages);
  * fetches the 72 document pages (each contains all of that law's articles) and
    parses them into one JSON file per law/language;
  * records source URLs and fetch provenance in a manifest.

It never calls /documents?, /recherche?, /journals?, /assistant? or any other
filtered endpoint, and it uses a plain identifying User-Agent rather than a
model-training crawler token.

Usage (from backend/):
    python tools/ingest_kanonix_corpus.py [--limit N] [--refresh]

Raw HTML is cached in the OS temp directory under ostade-kanonix-raw so that
re-runs do not re-download unchanged pages.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import unquote

import httpx
from lxml import html as lxml_html

SITEMAP_INDEX = "https://kanonix.app/sitemap.xml"
SITEMAP_ARTICLES = "https://kanonix.app/sitemaps/articles.xml"
BASE = "https://kanonix.app"
USER_AGENT = (
    "Mozilla/5.0 (compatible; OstadeLegalAssistant/1.0; "
    "+https://ostade.app/legal-assistant)"
)

OUT_DIR = Path(__file__).resolve().parents[1] / "app" / "agent" / "legal_corpus"
RAW_DIR = Path(tempfile.gettempdir()) / "ostade-kanonix-raw"
SITEMAP_DIR = RAW_DIR / "sitemaps"

REQUEST_DELAY = 0.25  # seconds between page fetches: be a polite reader
TIMEOUT = 90.0

UI_NOISE = (
    "اشرح هذه المادة",
    "فتح المادة",
    "شرح المادة",
    "تفسير المادة",
)
_WS = re.compile(r"\s+")
_SLUG = re.compile(r"/documents/([^/]+)-([a-z]{2})/articles/(.+)$")
_INSTRUMENT = re.compile(r"(?<![\d])(\d{2}-\d{2,4})(?![\d])")


def fold(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return _WS.sub(" ", text).strip().lower()


def clean(value: str) -> str:
    text = str(value or "")
    for noise in UI_NOISE:
        text = text.replace(noise, " ")
    text = text.replace("\u00a0", " ").replace("\u200e", " ").replace("\u200f", " ")
    text = _WS.sub(" ", text).strip()
    return text


def fetch(url: str, destination: Path, refresh: bool = False) -> str:
    if destination.exists() and not refresh and destination.stat().st_size > 0:
        return destination.read_text(encoding="utf-8", errors="replace")
    destination.parent.mkdir(parents=True, exist_ok=True)
    last_error: Optional[Exception] = None
    for attempt in range(5):
        try:
            response = httpx.get(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept-Language": "fr,ar;q=0.8,en;q=0.6",
                },
                timeout=TIMEOUT,
                follow_redirects=True,
            )
            response.raise_for_status()
            destination.write_text(response.text, encoding="utf-8")
            time.sleep(REQUEST_DELAY)
            return response.text
        except Exception as exc:  # transient 5xx / reset / timeout
            last_error = exc
            if attempt < 4:
                time.sleep(1.5 * (2 ** attempt))
    raise RuntimeError(f"failed to fetch {url} after 5 attempts: {last_error}")


def sitemap_urls(name: str, refresh: bool = False) -> List[str]:
    path = SITEMAP_DIR / f"{name}.xml"
    text = fetch(f"https://kanonix.app/sitemaps/{name}.xml", path, refresh)
    return [unquote(value) for value in re.findall(r"<loc>(.*?)</loc>", text)]


def article_url_map(refresh: bool = False) -> Dict[Tuple[str, str], str]:
    """Map (slug, article-number-label) -> canonical sitemap URL."""
    result: Dict[Tuple[str, str], str] = {}
    for url in sitemap_urls("articles", refresh):
        match = _SLUG.search(url)
        if not match:
            continue
        key, lang, number = match.groups()
        result[(f"{key}-{lang}", unquote(number))] = url
    return result


def document_targets(refresh: bool = False) -> List[Dict[str, str]]:
    """The 36 article-bearing laws in both languages, from articles.xml."""
    pairs = sorted(
        {
            (_SLUG.search(url).group(1), _SLUG.search(url).group(2))
            for url in sitemap_urls("articles", refresh)
            if _SLUG.search(url)
        }
    )
    return [
        {
            "slug": f"{key}-{lang}",
            "key": key,
            "lang": lang,
            "url": f"{BASE}/documents/{key}-{lang}",
        }
        for key, lang in pairs
    ]


def parse_article_number(label: str) -> Tuple[Optional[str], str]:
    """Return (number, suffix) from an article label in Arabic or French."""
    text = clean(label)
    text = re.sub(r"^(?:Article|المادة|المادّة|مادة)\s*", "", text, flags=re.I)
    arabic_words = {
        "الأولى": "1",
        "أولى": "1",
        "الاولي": "1",
        "أولي": "1",
        "الثانية": "2",
        "الثاني": "2",
    }
    for word, digit in arabic_words.items():
        text = text.replace(word, digit)
    match = re.match(r"(\d{1,4})\s*(.*)$", text)
    if not match:
        return None, ""
    number = match.group(1)
    remainder = clean(match.group(2)).strip(" .:—-\u064b\u064c\u064d\u064e")
    suffix = ""
    bis = re.match(r"(مكرر|bis|ter|quater)\b", remainder, flags=re.I)
    if bis:
        suffix = clean(bis.group(1))
    return number, suffix


def article_body(element: Any) -> str:
    paragraphs = [
        clean(" ".join(paragraph.itertext()))
        for paragraph in element.xpath(".//p")
    ]
    paragraphs = [p for p in paragraphs if p]
    if paragraphs:
        return "\n\n".join(paragraphs)
    return clean(element.text_content())


def parse_document(target: Dict[str, str], urls: Dict[Tuple[str, str], str]) -> Dict[str, Any]:
    slug = target["slug"]
    raw = fetch(target["url"], RAW_DIR / f"{slug}.html")
    doc = lxml_html.fromstring(raw)

    h1 = doc.xpath("//h1")
    title = clean(" ".join(h1[0].itertext())) if h1 else slug
    instrument_match = _INSTRUMENT.search(title)
    instrument = instrument_match.group(1) if instrument_match else ""

    journal_url = ""
    for href in doc.xpath("//a/@href"):
        if re.search(r"/journals/[0-9a-f-]{16,}", href):
            journal_url = href if href.startswith("http") else BASE + href
            break

    dz = next(
        (
            node
            for node in doc.xpath("//*[contains(concat(' ',normalize-space(@class),' '),' dz-text ')]")
        ),
        None,
    )
    if dz is None:
        raise RuntimeError(f"no dz-text container in {target['url']}")

    articles: List[Dict[str, Any]] = []
    heading = ""
    amendment_notes = ""
    for child in dz:
        tag = child.tag.lower() if isinstance(child.tag, str) else ""
        if tag in {"h2", "h3", "h4"}:
            heading = clean(" ".join(child.itertext()))
            continue
        if tag != "div":
            continue
        sections = child.xpath(
            ".//section[.//*[contains(concat(' ',normalize-space(@class),' '),' legal-text ')]]"
        )
        if not sections:
            # Trailing "amended articles not shown in extracted text" block.
            text = clean(" ".join(child.itertext()))
            if ("معد" in text and "المادة" in text) or "modifi" in fold(text):
                amendment_notes = text[:20000]
            continue
        section = sections[0]
        section_text = clean(" ".join(section.itertext()))
        marker = re.search(r"(Article|المادة|المادّة|مادة)\s*", section_text, flags=re.I)
        label = section_text[marker.start():] if marker else section_text
        for noise in UI_NOISE:
            label = label.split(noise)[0]
        number, suffix = parse_article_number(label)
        legal_texts = section.xpath(
            ".//*[contains(concat(' ',normalize-space(@class),' '),' legal-text ')]"
        )
        if not number or not legal_texts:
            continue
        body = article_body(legal_texts[0])
        if not body:
            continue
        url_key = number + ((" " + suffix) if suffix else "")
        source_url = urls.get((slug, url_key)) or urls.get((slug, number))
        if not source_url:
            source_url = f"{BASE}/documents/{slug}/articles/{number}"
        articles.append(
            {
                "n": number,
                "suffix": suffix,
                "heading": heading,
                "text": body,
                "url": source_url,
            }
        )

    # Deduplicate repeated article numbers, keeping the longest body.
    unique: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for article in articles:
        key = (article["n"], article["suffix"])
        existing = unique.get(key)
        if existing is None or len(article["text"]) > len(existing["text"]):
            unique[key] = article

    return {
        "key": target["key"],
        "lang": target["lang"],
        "slug": slug,
        "instrument": instrument,
        "title": title,
        "source_url": target["url"],
        "journal_url": journal_url,
        "article_count": len(unique),
        "amendments": amendment_notes,
        "articles": [unique[key] for key in sorted(unique, key=lambda item: (int(item[0]), item[1]))],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=0, help="only ingest the first N documents")
    parser.add_argument("--refresh", action="store_true", help="re-download cached pages")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "documents").mkdir(parents=True, exist_ok=True)

    # Confirm the compliance file is still present before using the sitemap.
    robots = fetch(f"{BASE}/robots.txt", RAW_DIR / "robots.txt", args.refresh)
    if "sitemap" not in fold(robots) and "User-agent" not in robots:
        raise RuntimeError("robots.txt unavailable; refusing to crawl")

    urls = article_url_map(args.refresh)
    targets = document_targets(args.refresh)
    if args.limit:
        targets = targets[: args.limit]
    print(f"ingesting {len(targets)} document pages, {len(urls)} sitemap article URLs")

    manifest_docs: List[Dict[str, Any]] = []
    total_articles = 0
    for index, target in enumerate(targets, start=1):
        data = parse_document(target, urls)
        filename = f"documents/{data['slug']}.json"
        (OUT_DIR / filename).write_text(
            json.dumps(data, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        total_articles += data["article_count"]
        manifest_docs.append(
            {
                "key": data["key"],
                "lang": data["lang"],
                "slug": data["slug"],
                "instrument": data["instrument"],
                "title": data["title"],
                "source_url": data["source_url"],
                "journal_url": data["journal_url"],
                "article_count": data["article_count"],
                "file": filename,
            }
        )
        print(
            f"[{index:>3}/{len(targets)}] {data['slug']:<28} "
            f"articles={data['article_count']:>5}  {data['title'][:70]}"
        )

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": BASE,
        "sitemap": SITEMAP_ARTICLES,
        "user_agent": USER_AGENT,
        "compliance": "sitemap-listed public texts only; no filtered/list/search endpoints",
        "documents": manifest_docs,
        "totals": {"documents": len(manifest_docs), "articles": total_articles},
    }
    (OUT_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"wrote {len(manifest_docs)} documents, {total_articles} articles to {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
