"""Exact Algerian statutory-article lookup.

Members regularly ask for one precise provision ("article 446 du code de
commerce", "art. 73 de la loi 90-11", "المادة 446 من قانون التجارة").  A
generic web search answers those questions badly: it returns a foreign code
(the US Uniform Commercial Code), a gazette issue about something else, or a
blog post.  This module resolves the citation against a catalogue of
consolidated Algerian codes, downloads the canonical text once, caches it on
disk, and returns the exact article so the answer can lead with the real
provision instead of a guess.

Design rules:

* Only real, downloadable texts are listed.  A code without a verified source
  is absent, so the caller falls back to normal research instead of inventing.
* Every answer names the instrument, the article and the publisher, and says
  when a copy is not consolidated.
* Nothing here needs an LLM: the deterministic answer quotes the article
  verbatim and adds short glosses of its technical terms.
"""

from __future__ import annotations

import html as html_module
import json
import os
import re
import tempfile
import time
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import httpx

CACHE_DAYS = 90
FETCH_TIMEOUT = 40.0
# The consolidated Criminal Code alone is above one million characters.
MAX_CACHE_CHARS = 2_000_000

# Plain browser User-Agent: at least one publisher (clr.africanchildforum.org)
# resets the connection when it sees a custom product token.
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

# Texts shipped with the application, extracted once from the canonical
# documents.  They make the first exact-article lookup instant and keep it
# working when a publisher site is unreachable.
SEED_DIR = Path(__file__).with_name("legal_seed")

# Hosts that publish foreign statute consolidations.  For an Algerian question
# these are noise: a US Uniform Commercial Code page must never answer
# "article 446 du code de commerce algérien".
FOREIGN_CODE_HOSTS = (
    "uniformlaws.org",
    "law.cornell.edu",
    "legifrance.gouv.fr",
    "codes.droit.org",
    "law.justia.com",
    "findlaw.com",
)


# ---------------------------------------------------------------------------
# Catalogue
# ---------------------------------------------------------------------------
# ``start``/``end`` delimit the article numbers contained in each part, so a
# citation is resolved to one download instead of the whole code.


def _part(url: str, start: int, end: int, fallback: str = "") -> Dict[str, Any]:
    return {"url": url, "start": start, "end": end, "fallback": fallback or ""}


_COMMERCE_BASE = (
    "https://www.commerce.gov.dz/media/reglementation/source/concurrence/"
    "code-commerce/fr"
)

CODES: List[Dict[str, Any]] = [
    {
        "key": "commerce",
        "titles": {
            "ar": "قانون التجارة",
            "fr": "Code de commerce",
            "en": "Commercial Code",
        },
        "instrument": {
            "ar": (
                "الأمر رقم 75-59 المؤرخ في 26 سبتمبر 1975 المتضمن قانون التجارة، "
                "المعدل والمتمم"
            ),
            "fr": (
                "Ordonnance n° 75-59 du 26 septembre 1975 portant code de commerce, "
                "modifiée et complétée"
            ),
            "en": (
                "Ordinance No. 75-59 of 26 September 1975 on the Commercial Code, "
                "as amended and completed"
            ),
        },
        "aliases": [
            "code de commerce",
            "code du commerce",
            "code commerce",
            "code des societes",
            "commercial code",
            "code of commerce",
            "business code",
            "companies code",
            "قانون التجارة",
            "قانون تجاري",
            "مدونة التجارة",
        ],
        "instruments": ["75-59", "75 59"],
        "publisher": {
            "ar": "وزارة التجارة الجزائرية",
            "fr": "Ministère du Commerce (Algérie)",
            "en": "Algerian Ministry of Commerce",
        },
        "official": True,
        "consolidated": True,
        "parts": [
            _part(
                f"{_COMMERCE_BASE}/livre1ccfr.pdf",
                1,
                74,
                "http://lexalgeria.free.fr/commerce1.htm",
            ),
            _part(
                f"{_COMMERCE_BASE}/livre2ccfr.pdf",
                75,
                216,
                "http://lexalgeria.free.fr/commerce2.htm",
            ),
            _part(
                f"{_COMMERCE_BASE}/livre3ccfr.pdf",
                217,
                388,
                "http://lexalgeria.free.fr/commerce3.htm",
            ),
            _part(
                f"{_COMMERCE_BASE}/livre4ccfr.pdf",
                389,
                543,
                "http://lexalgeria.free.fr/commerce4.htm",
            ),
            # The Ministry file really is spelled with a double "l".
            _part(
                f"{_COMMERCE_BASE}/llivre5ccfr.pdf",
                544,
                900,
                "http://lexalgeria.free.fr/commerce5.htm",
            ),
        ],
    },
    {
        "key": "travail",
        "titles": {
            "ar": "قانون علاقات العمل",
            "fr": "Code des relations de travail",
            "en": "Labour Relations Code",
        },
        "instrument": {
            "ar": (
                "القانون رقم 90-11 المؤرخ في 21 أبريل 1990 المتعلق بعلاقات العمل، "
                "المعدل والمتمم"
            ),
            "fr": (
                "Loi n° 90-11 du 21 avril 1990 relative aux relations de travail, "
                "modifiée et complétée"
            ),
            "en": (
                "Law No. 90-11 of 21 April 1990 on labour relations, as amended "
                "and completed"
            ),
        },
        "aliases": [
            "code du travail",
            "code des relations de travail",
            "code travail",
            "loi 90-11",
            "labour code",
            "labor code",
            "employment code",
            "قانون العمل",
            "علاقات العمل",
            "قانون علاقات العمل",
        ],
        "instruments": ["90-11", "90 11"],
        "publisher": {
            "ar": "جامعة بجاية (نسخة موحدة)",
            "fr": "Université de Béjaïa (texte consolidé)",
            "en": "University of Béjaïa (consolidated text)",
        },
        "official": False,
        "consolidated": True,
        "parts": [
            _part(
                "https://www.univ-bejaia.dz/doc/vrdpo2018/"
                "Loi%20n%C2%B0%2090-11%20du%2021%20avril%201990%20relative%20aux%20"
                "relations%20de%20travail%20compl%C3%A9t%C3%A9e.pdf",
                1,
                200,
                "https://natlex.ilo.org/dyn/natlex2/natlex2/files/download/9557/DZA-9557.pdf",
            )
        ],
    },
    {
        "key": "penal",
        "titles": {
            "ar": "قانون العقوبات",
            "fr": "Code pénal",
            "en": "Criminal Code",
        },
        "instrument": {
            "ar": "الأمر رقم 66-156 المؤرخ في 8 يونيو 1966 المتضمن قانون العقوبات، المعدل والمتمم",
            "fr": (
                "Ordonnance n° 66-156 du 8 juin 1966 portant code pénal, "
                "modifiée et complétée"
            ),
            "en": (
                "Ordinance No. 66-156 of 8 June 1966 on the Criminal Code, "
                "as amended and completed"
            ),
        },
        "aliases": [
            "code penal",
            "code criminel",
            "penal code",
            "criminal code",
            "قانون العقوبات",
            "قانون عقوبات",
        ],
        "instruments": ["66-156", "66 156"],
        "publisher": {
            "ar": "نسخة موحدة 2015 (IEDJA)",
            "fr": "Texte consolidé 2015 (IEDJA)",
            "en": "2015 consolidated text (IEDJA)",
        },
        "official": False,
        "consolidated": True,
        "parts": [
            _part(
                "https://iedja.org/wp-content/uploads/2017/12/"
                "Code-p%C3%A9nal-Alg%C3%A9rie-2015.pdf",
                1,
                700,
            )
        ],
    },
    {
        "key": "civil",
        "titles": {
            "ar": "القانون المدني",
            "fr": "Code civil",
            "en": "Civil Code",
        },
        "instrument": {
            "ar": "الأمر رقم 75-58 المؤرخ في 26 سبتمبر 1975 المتضمن القانون المدني",
            "fr": "Ordonnance n° 75-58 du 26 septembre 1975 portant code civil",
            "en": "Ordinance No. 75-58 of 26 September 1975 on the Civil Code",
        },
        "aliases": [
            "code civil",
            "civil code",
            "civil law",
            "algerian civil code",
            "algerian civil law",
            "القانون المدني",
            "قانون مدني",
        ],
        "instruments": ["75-58", "75 58"],
        "publisher": {
            "ar": "نسخة أصلية لسنة 1975 (African Child Policy Forum)",
            "fr": "Texte de 1975 (African Child Policy Forum)",
            "en": "1975 text (African Child Policy Forum)",
        },
        "official": False,
        # The available copy is the original 1975 text, not the consolidated
        # version, so every answer must carry the warning below.
        "consolidated": False,
        "parts": [
            _part(
                "https://clr.africanchildforum.org/Legislation%20Per%20Country/"
                "algeria/algeria_civilcode_1975_fr.pdf",
                1,
                1100,
            )
        ],
    },
    {
        "key": "wilaya",
        "titles": {
            "ar": "قانون الولاية",
            "fr": "Loi sur la wilaya",
            "en": "Wilaya Law",
        },
        "instrument": {
            "ar": "القانون رقم 12-07 المؤرخ في 21 فيفري 2012 المتعلق بالولاية",
            "fr": "Loi n° 12-07 du 21 février 2012 relative à la wilaya",
            "en": "Law No. 12-07 of 21 February 2012 on the wilaya",
        },
        "aliases": [
            "loi 12-07",
            "loi 12 07",
            "loi sur la wilaya",
            "loi relative a la wilaya",
            "code de la wilaya",
            "law 12-07",
            "wilaya law",
            "قانون الولاية",
            "قانون 12-07",
        ],
        "instruments": ["12-07", "12 07"],
        "publisher": {
            "ar": "الجريدة الرسمية عدد 12 لسنة 2012",
            "fr": "Journal officiel n° 12 du 29 février 2012",
            "en": "Official Journal No. 12 of 29 February 2012",
        },
        "official": True,
        # The seed holds the articles relevant to the wali's representation of
        # the State; it is an extract of the Official Journal, not a full
        # consolidation, so answers must still point to the JORADP issue.
        "consolidated": False,
        "parts": [
            _part(
                "https://www.joradp.dz/FTP/jo-francais/2012/F2012012.pdf",
                1,
                200,
            )
        ],
    },
]

_BY_KEY: Dict[str, Dict[str, Any]] = {code["key"]: code for code in CODES}
_FOREIGN_CODE_HOSTS = FOREIGN_CODE_HOSTS


# ---------------------------------------------------------------------------
# Bundled corpus of public Algerian legal texts
# ---------------------------------------------------------------------------
# The corpus ingestion tool builds legal_corpus/ from sitemap-listed public
# texts.  It holds 36 Algerian laws in Arabic and French with every article,
# so exact citations resolve offline and instantly, and natural-language
# questions can be grounded in real article text (see corpus_search.py).
CORPUS_DIR = Path(__file__).with_name("legal_corpus")

_CORPUS_EN_TITLES = {
    "03-10": "Environment Law",
    "04-02": "Consumer Protection Law",
    "05-12": "Water Law",
    "06-02": "Notary Law",
    "08-09": "Civil and Administrative Procedure Code",
    "11-10": "Commune Law",
    "12-07": "Wilaya Law",
    "13-07": "Law on Lawyers",
    "15-12": "Child Protection Law",
    "18-05": "Electronic Commerce Law",
    "18-11": "Health Law",
    "19-13": "Hydrocarbons Law",
    "22-18": "Investment Law",
    "23-09": "Monetary and Banking Law",
    "23-12": "Public Contracts Law",
    "25-14": "Criminal Procedure Code",
    "26-09": "Road Traffic Law",
    "79-07": "Customs Law",
    "83-11": "Social Insurance Law",
    "84-11": "Family Code",
    "90-11": "Labour Relations Code",
    "90-29": "Planning and Urban Development Law",
    "03-03": "Competition Ordinance",
    "06-03": "Civil Service Ordinance",
    "21-01": "Elections Ordinance",
    "26-01": "Military Justice Ordinance",
    "66-156": "Criminal Code",
    "70-86": "Nationality Code",
    "75-58": "Civil Code",
    "75-59": "Commercial Code",
    "76-101": "Direct Tax Code",
    "76-102": "Turnover Tax Code",
    "76-103": "Stamp Duty Law",
    "76-105": "Registration Code",
    "76-80": "Maritime Code",
    "95-07": "Insurance Code",
}

_CORPUS_LEGACY = {
    "civil": "ordonnance-75-58",
    "commerce": "ordonnance-75-59",
    "penal": "ordonnance-66-156",
    "travail": "loi-90-11",
    "wilaya": "loi-12-07",
}

_CORPUS_PUBLISHER = {
    "ar": "الجريدة الرسمية للجمهورية الجزائرية الديمقراطية الشعبية",
    "fr": "Journal officiel de la République algérienne démocratique et populaire",
    "en": "Official Journal of the People's Democratic Republic of Algeria",
}

_manifest_cache: Optional[Dict[str, Any]] = None
_corpus_docs: Dict[str, Dict[str, Any]] = {}
_corpus_codes: Dict[str, Dict[str, Any]] = {}


def corpus_manifest() -> Dict[str, Any]:
    """Manifest of the bundled corpus (empty when the corpus is not shipped)."""
    global _manifest_cache
    if _manifest_cache is None:
        path = CORPUS_DIR / "manifest.json"
        try:
            _manifest_cache = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _manifest_cache = {"documents": [], "totals": {"articles": 0}}
    return _manifest_cache


def corpus_stats() -> Dict[str, Any]:
    manifest = corpus_manifest()
    return {
        "available": bool(manifest.get("documents")),
        "documents": len(manifest.get("documents") or []),
        "articles": int((manifest.get("totals") or {}).get("articles") or 0),
        # Internal build provenance stays in the manifest; it is not a UI source.
        "source": "Official Journal of the People's Democratic Republic of Algeria",
        "generated_at": manifest.get("generated_at", ""),
    }


_OFFICIAL_JOURNAL_URL = "https://www.joradp.dz/"


def official_corpus_url(key: str) -> str:
    """Public source URL for a bundled law, never an ingestion-host URL."""
    legacy = _CORPUS_LEGACY.get(key)
    code = _BY_KEY.get(key) or (_BY_KEY.get(legacy) if legacy else None)
    for part in (code or {}).get("parts") or []:
        url = str(part.get("url") or "").strip()
        if url:
            return url
    return _OFFICIAL_JOURNAL_URL


def corpus_document(slug: str) -> Optional[Dict[str, Any]]:
    if slug in _corpus_docs:
        return _corpus_docs[slug]
    entry = next(
        (d for d in corpus_manifest().get("documents", []) if d.get("slug") == slug),
        None,
    )
    if not entry:
        return None
    try:
        data = json.loads((CORPUS_DIR / entry["file"]).read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError):
        return None
    _corpus_docs[slug] = data
    return data


def _corpus_short_aliases(title: str) -> List[str]:
    """Names like 'code de commerce' inside a full instrument title."""
    aliases: List[str] = []
    text = str(title or "")
    for marker in ("portant ", "relative au ", "relative à ", "relative aux ",
                   "concernant ", "instituant ", "portant code "):
        index = text.lower().find(marker)
        if index >= 0:
            phrase = text[index + len(marker):].split(" du ")[0].split(" du,")[0]
            phrase = phrase.split(",")[0].strip(" .:")
            if len(phrase) > 6:
                aliases.append(phrase)
    return aliases


def _build_corpus_codes() -> List[Dict[str, Any]]:
    by_key: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for entry in corpus_manifest().get("documents", []):
        by_key.setdefault(entry["key"], {})[entry["lang"]] = entry

    legacy_aliases: Dict[str, List[str]] = {}
    for legacy_key, target in _CORPUS_LEGACY.items():
        legacy = _BY_KEY.get(legacy_key)
        if legacy:
            legacy_aliases.setdefault(target, []).extend(legacy["aliases"])

    codes: List[Dict[str, Any]] = []
    for key, docs in sorted(by_key.items()):
        fr = docs.get("fr") or docs.get("ar")
        ar = docs.get("ar") or docs.get("fr")
        instrument = str(fr.get("instrument") or "").strip()
        english = _CORPUS_EN_TITLES.get(instrument, str(fr.get("title") or key))
        aliases = [
            key,
            key.replace("-", " "),
            instrument,
            instrument.replace("-", " "),
            str(fr.get("title") or ""),
            str(ar.get("title") or ""),
            english,
        ]
        extra_aliases = {
            "84-11": ["family code", "algerian family code", "code de la famille"],
            "90-11": ["labour law", "labor law", "labour code", "labor code", "code du travail", "loi sur les relations de travail"],
            "75-59": ["commercial code", "algerian commercial code", "code de commerce"],
            "75-58": ["civil code", "civil law", "algerian civil code", "algerian civil law", "code civil"],
            "90-29": ["planning and urban development law", "building permit law", "loi damenagement", "loi sur urbanisme"],
            "08-09": ["civil procedure code", "code de procedure civile", "civil and administrative procedure code"],
        }
        aliases.extend(extra_aliases.get(instrument, []))
        aliases.extend(_corpus_short_aliases(str(fr.get("title") or "")))
        aliases.extend(legacy_aliases.get(key, []))
        aliases = [alias for alias in dict.fromkeys(aliases) if alias]
        codes.append(
            {
                "key": key,
                "titles": {
                    "ar": str(ar.get("title") or english),
                    "fr": str(fr.get("title") or english),
                    "en": english,
                },
                "instrument": {
                    "ar": str(ar.get("title") or english),
                    "fr": str(fr.get("title") or english),
                    "en": f"{english} ({instrument})" if instrument else english,
                },
                "aliases": aliases,
                "instruments": [instrument, instrument.replace("-", " ")] if instrument else [],
                "publisher": dict(_CORPUS_PUBLISHER),
                "official": True,
                "consolidated": True,
                "corpus": True,
                "parts": [],
            }
        )
    return codes


for _generated in _build_corpus_codes():
    if _generated["key"] not in _BY_KEY:
        CODES.append(_generated)
        _BY_KEY[_generated["key"]] = _generated
        _corpus_codes[_generated["key"]] = _generated


def corpus_code(key: str) -> Optional[Dict[str, Any]]:
    return _corpus_codes.get(key)


def corpus_slug_for_key(key: str) -> Optional[str]:
    """Curated key -> bundled corpus key (same key when it is already corpus)."""
    if key in _CORPUS_LEGACY:
        return _CORPUS_LEGACY[key]
    return key if key in _corpus_codes else None


def corpus_lookup(
    key: str,
    number: str,
    suffix: str = "",
    lang: str = "en",
) -> Optional[Dict[str, Any]]:
    """Resolve an article from the bundled corpus into the standard ``found`` shape."""
    corpus_key = corpus_slug_for_key(key)
    if not corpus_key:
        return None
    preferred = lang if lang in ("ar", "fr") else "fr"
    fallback = "ar" if preferred == "fr" else "fr"
    document = corpus_document(f"{corpus_key}-{preferred}") or corpus_document(
        f"{corpus_key}-{fallback}"
    )
    if not document:
        return None
    if document.get("lang") not in (preferred, "ar", "fr"):
        return None

    target = str(number).strip()
    wanted_suffix = str(suffix or "").strip().lower()
    article = None
    for item in document.get("articles", []):
        if str(item.get("n")) != target:
            continue
        item_suffix = str(item.get("suffix") or "").lower()
        if wanted_suffix and wanted_suffix not in item_suffix:
            continue
        if article is None or len(item.get("text") or "") > len(article.get("text") or ""):
            article = item
    if not article:
        return None

    notes = str(document.get("amendments") or "")
    article_notes: List[str] = []
    amended = False
    repealed = False
    if notes and target:
        for chunk in re.split(r"(?=المادة\s*\d|\bArticle\s*\d)", notes):
            if re.search(r"(?:المادة|Article)\s*" + re.escape(target) + r"\b", chunk, re.I):
                article_notes.append(" ".join(chunk.split())[:400])
                amended = True
                if re.search(r"abrog|ملغاة|ملغي", chunk, re.I):
                    repealed = True

    # The curated codes carried amendment/repeal notes that the clean corpus
    # article pages do not repeat.  Keep that legal-status metadata when the
    # corpus key corresponds to one of those codes; the article text and source
    # URL still come from the corpus so the quotation itself is exact.
    legacy_key = next(
        (legacy for legacy, corpus in _CORPUS_LEGACY.items() if corpus == corpus_key),
        "",
    )
    legacy_code = _BY_KEY.get(legacy_key)
    if legacy_code and legacy_code.get("parts") and not repealed:
        part_index = _part_index_for(legacy_code, target)
        legacy_text = ""
        cache = _cache_path(legacy_code["key"], part_index)
        try:
            if cache.is_file() and time.time() - cache.stat().st_mtime < CACHE_DAYS * 86400:
                legacy_text = cache.read_text(encoding="utf-8")
        except OSError:
            pass
        if not legacy_text:
            try:
                seed = _seed_path(legacy_code["key"], part_index)
                if seed.is_file():
                    legacy_text = seed.read_text(encoding="utf-8")
            except OSError:
                pass
        legacy_article = (
            extract_article(legacy_text, target, suffix) if legacy_text else None
        )
        if legacy_article:
            repealed = bool(legacy_article.get("repealed"))
            amended = amended or bool(legacy_article.get("amended"))
            if legacy_article.get("notes") and legacy_article["notes"] not in article_notes:
                article_notes.insert(0, legacy_article["notes"][:400])

    cross_refs: List[str] = []
    for match in _ARTICLE_RE.finditer(str(article.get("text") or "")):
        value = match.group(1)
        if value not in cross_refs:
            cross_refs.append(value)
        if len(cross_refs) >= 5:
            break

    # Keep the curated identity (titles, publisher, status warnings) when this
    # corpus law is one of the established codes.  The article body still comes
    # from the exact corpus article; the public link points to the Official Journal.
    code = (
        _BY_KEY.get(key)
        if key in _CORPUS_LEGACY
        else (_corpus_codes.get(corpus_key) or _BY_KEY.get(key) or _BY_KEY.get(corpus_key))
    )
    if not code:
        return None
    return {
        "code": code,
        "citation": {
            "code": code["key"],
            "article": target,
            "suffix": str(article.get("suffix") or ""),
            "raw": f"article {target}",
        },
        "part_index": 0,
        "part": {"url": article.get("url") or "", "corpus": True},
        "article": {
            "number": target,
            "suffix": str(article.get("suffix") or ""),
            "heading": str(article.get("heading") or ""),
            "text": str(article.get("text") or ""),
            "notes": "\n".join(article_notes[:3]),
            "repealed": repealed,
            "amended": amended,
            "cross_refs": cross_refs,
        },
        "url": official_corpus_url(corpus_key),
        "journal_url": _OFFICIAL_JOURNAL_URL,
        "language": lang,
        "source": "Official Journal of Algeria",
        "reference_copy": True,
        "authoritative_origin": "Official Gazette text to be verified",
    }


# ---------------------------------------------------------------------------
# Glosses
# ---------------------------------------------------------------------------
# Statutory wording is dense.  Explaining the technical terms found in the
# article makes the deterministic answer genuinely useful without paraphrasing
# the law itself.

GLOSSARY: "Dict[str, Dict[str, str]]" = {
    "rechange": {
        "fr": "Le rechange est la somme que le porteur d'une lettre de change impayée peut réclamer en plus du montant de l'effet : frais de protêt, commission et intérêts.",
        "en": "Rechange (exchange charges) is the extra sum the holder of a dishonoured bill of exchange may claim: protest costs, commission and interest.",
        "ar": "الرجع (rechange) مبلغ إضافي يطالب به حامل الكمبيالة غير المدفوعة مقابل مصاريف الاحتجاج والعمولة والفوائد.",
    },
    "lettre de change": {
        "fr": "Écrit par lequel le tireur donne l'ordre au tiré de payer une somme au porteur à une échéance déterminée.",
        "en": "A written instrument by which the drawer orders the drawee to pay a sum to the holder at a set date.",
        "ar": "ورقة تجارية يأمر بموجبها الساحب المسحوب عليه بأن يدفع مبلغا للحامل في تاريخ الاستحقاق.",
    },
    "billet a ordre": {
        "fr": "Promesse de payer une somme à une personne déterminée, souscrite par le souscripteur.",
        "en": "A promise to pay a sum to a named person, given by the maker of the instrument.",
        "ar": "تعهد بالدفع لمستفيد معين يصدره محرر السند.",
    },
    "cheque": {
        "fr": "Instrument de paiement par lequel le tireur donne l'ordre à sa banque de payer un bénéficiaire.",
        "en": "A payment instrument by which the drawer orders the bank to pay a named beneficiary.",
        "ar": "أداة وفاء يأمر بها الساحب مصرفه بدفع مبلغ للمستفيد.",
    },
    "protestation": {
        "fr": "Acte officiel constatant le défaut d'acceptation ou de paiement d'un effet de commerce.",
        "en": "A formal record that a bill was not accepted or not paid.",
        "ar": "محضر رسمي يثبت رفض القبول أو عدم الدفع.",
    },
    "protest": {
        "fr": "Acte officiel constatant le défaut d'acceptation ou de paiement d'un effet de commerce.",
        "en": "A formal record that a bill was not accepted or not paid.",
        "ar": "محضر رسمي يثبت رفض القبول أو عدم الدفع.",
    },
    "endossement": {
        "fr": "Transmission d'un effet de commerce par signature au dos de l'effet ; l'endosseur reste garant du paiement.",
        "en": "Transfer of a bill by signing the back of it; the endorser remains liable for payment.",
        "ar": "تحويل الورقة التجارية بالتوقيع على ظهرها، ويبقى المظهر ضامنا للدفع.",
    },
    "aval": {
        "fr": "Garantie personnelle du paiement d'un effet donnée par un tiers (l'avaliseur).",
        "en": "A personal guarantee of payment of a bill given by a third party (avaliseur).",
        "ar": "ضمان شخصي لدفع الورقة التجارية يقدمه الغير (الضامن).",
    },
    "echeance": {
        "fr": "Date à laquelle l'effet doit être payé.",
        "en": "The date on which the bill falls due.",
        "ar": "التاريخ الذي يجب فيه دفع الورقة التجارية.",
    },
    "fonds de commerce": {
        "fr": "Ensemble des biens mobiliers affectés à une activité commerciale, comprenant obligatoirement la clientèle et l'achalandage.",
        "en": "The movable assets used in a business, which always include goodwill and clientele.",
        "ar": "مجموع الأموال المنقولة المخصصة لنشاط تجاري، ويشمل وجوبا الزبائن والسمعة التجارية.",
    },
    "nantissement": {
        "fr": "Sûreté réelle sur un bien ou un fonds de commerce, sans dépossession du débiteur.",
        "en": "A security interest over an asset or business, granted without the debtor giving up possession.",
        "ar": "تأمين عيني على مال أو محل تجاري دون تجريد المدين من الحيازة.",
    },
    "commercant": {
        "fr": "Personne qui exerce des actes de commerce à titre professionnel.",
        "en": "A person who carries out commercial acts as a profession.",
        "ar": "شخص يمارس الأعمال التجارية على سبيل الاحتراف.",
    },
    "registre du commerce": {
        "fr": "Registre officiel où sont immatriculés les commerçants et les sociétés.",
        "en": "The official register in which traders and companies are entered.",
        "ar": "سجل رسمي تقيد فيه أسماء التجار والشركات.",
    },
    "societe": {
        "fr": "Contrat par lequel des personnes mettent en commun des biens pour exploiter une activité et partager les bénéfices.",
        "en": "A contract by which persons pool assets to run a business and share the profits.",
        "ar": "عقد يضع بموجبه الأشخاص أموالا مشتركة لاستغلال نشاط وتقاسم الأرباح.",
    },
    "gerant": {
        "fr": "Personne chargée de la gestion d'une société.",
        "en": "The person managing a company.",
        "ar": "الشخص المكلف بتسيير الشركة.",
    },
    "assemblee generale": {
        "fr": "Réunion des associés ou actionnaires qui prend les décisions majeures de la société.",
        "en": "The meeting of partners or shareholders that takes the company's major decisions.",
        "ar": "اجتماع الشركاء أو المساهمين الذي يتخذ القرارات الكبرى للشركة.",
    },
    "capital social": {
        "fr": "Somme des apports des associés ou actionnaires à la société.",
        "en": "The total contributions of the partners or shareholders to the company.",
        "ar": "مجموع حصص الشركاء أو المساهمين في الشركة.",
    },
    "bail": {
        "fr": "Contrat par lequel le bailleur met un bien à la disposition du locataire moyennant un loyer.",
        "en": "A lease: the landlord makes property available to the tenant for rent.",
        "ar": "عقد يضع بموجبه المؤجر مالا تحت تصرف المستأجر مقابل إيجار.",
    },
    "prescription": {
        "fr": "Extinction d'un droit ou d'une action après un délai fixé par la loi.",
        "en": "The lapse of a right or action after the period fixed by law.",
        "ar": "سقوط حق أو دعوى بعد انقضاء المدة التي يحددها القانون.",
    },
    "force majeure": {
        "fr": "Événement imprévisible et irrésistible qui excuse l'inexécution d'une obligation.",
        "en": "An unforeseeable and irresistible event that excuses non-performance.",
        "ar": "حادث غير متوقع ولا يمكن مقاومته يعفي من تنفيذ الالتزام.",
    },
    "dol": {
        "fr": "Manœuvres frauduleuses destinées à tromper le consentement d'une partie.",
        "en": "Intentional misrepresentation used to obtain another party's consent.",
        "ar": "تضليل متعمد يدفع الطرف الآخر إلى الرضا.",
    },
    "clause penale": {
        "fr": "Clause fixant à l'avance l'indemnité due en cas d'inexécution.",
        "en": "A clause fixing in advance the compensation payable for non-performance.",
        "ar": "شرط يحدد مسبقا التعويض المستحق عند الإخلال بالتنفيذ.",
    },
    "dommages-interets": {
        "fr": "Somme versée pour réparer le préjudice causé par une faute ou un manquement.",
        "en": "Money awarded to repair loss caused by a wrong or a breach.",
        "ar": "مبلغ يدفع لجبر الضرر الناتج عن خطأ أو إخلال.",
    },
    "nullite": {
        "fr": "Sanction qui prive un acte de ses effets parce qu'il ne remplit pas les conditions légales.",
        "en": "The sanction that deprives an act of effect because it fails a legal condition.",
        "ar": "جزاء يزيل آثار التصرف لعدم استيفائه الشروط القانونية.",
    },
    "licenciement": {
        "fr": "Rupture du contrat de travail à l'initiative de l'employeur.",
        "en": "Termination of the employment contract at the employer's initiative.",
        "ar": "إنهاء عقد العمل بمبادرة من المستخدم.",
    },
    "faute grave": {
        "fr": "Manquement suffisamment sérieux pour justifier un licenciement sans préavis ni indemnité.",
        "en": "Misconduct serious enough to justify dismissal without notice or compensation.",
        "ar": "خطأ جسيم يبرر التسريح دون إشعار مسبق أو تعويض.",
    },
    "preavis": {
        "fr": "Délai qui doit s'écouler avant que la rupture du contrat ne produise effet.",
        "en": "The notice period that must run before a termination takes effect.",
        "ar": "المدة الواجب احترامها قبل أن ينتج إنهاء العقد أثره.",
    },
    "salaire": {
        "fr": "Rémunération versée en contrepartie du travail fourni.",
        "en": "Pay given in return for work performed.",
        "ar": "الأجر المدفوع مقابل العمل المنجز.",
    },
    "contrat de travail": {
        "fr": "Contrat par lequel une personne s'engage à travailler sous l'autorité d'un employeur moyennant rémunération.",
        "en": "A contract under which a person works under an employer's authority for pay.",
        "ar": "عقد يلتزم بموجبه الشخص بالعمل تحت سلطة المستخدم مقابل أجر.",
    },
    "convention collective": {
        "fr": "Accord entre employeurs et organisations de travailleurs fixant les conditions de travail.",
        "en": "An agreement between employers and workers' organisations setting working conditions.",
        "ar": "اتفاق بين المستخدمين وتنظيمات العمال يحدد ظروف العمل.",
    },
    "garde a vue": {
        "fr": "Rétention d'une personne par la police judiciaire pendant l'enquête.",
        "en": "Police custody during a criminal investigation.",
        "ar": "احتجاز الشخص من طرف الضبطية القضائية أثناء التحقيق.",
    },
    "detention provisoire": {
        "fr": "Mesure de privation de liberté ordonnée par un juge avant le jugement.",
        "en": "Pre-trial detention ordered by a judge before judgment.",
        "ar": "حبس احتياطي تأمر به الجهة القضائية قبل الفصل في القضية.",
    },
    "recidive": {
        "fr": "Commission d'une nouvelle infraction après une condamnation définitive.",
        "en": "Committing a further offence after a final conviction.",
        "ar": "ارتكاب جريمة جديدة بعد عقوبة نهائية.",
    },
    "abroge": {
        "fr": "Disposition supprimée : elle n'a plus de force obligatoire.",
        "en": "The provision has been repealed and no longer has legal force.",
        "ar": "نص ملغى لم تعد له قوة إلزامية.",
    },
    "hypotheque": {
        "fr": "Sûreté réelle sur un immeuble, sans dépossession du propriétaire.",
        "en": "A mortgage over immovable property, without the owner giving up possession.",
        "ar": "تأمين عيني على عقار دون تجريد المالك من الحيازة.",
    },
    "succession": {
        "fr": "Transmission du patrimoine d'une personne décédée à ses héritiers.",
        "en": "The transfer of a deceased person's estate to the heirs.",
        "ar": "انتقال ذمة المتوفى إلى ورثته.",
    },
    "pension alimentaire": {
        "fr": "Somme versée pour subvenir aux besoins d'un proche (enfant, conjoint, ascendant).",
        "en": "Money paid to support a relative (child, spouse or ascendant).",
        "ar": "مبلغ يدفع للإنفاق على أحد الأقارب (ولد أو زوج أو أصل).",
    },
    "kafala": {
        "fr": "Recueil légal d'un enfant mineur, sans création de filiation.",
        "en": "Legal guardianship of a minor, without creating a parent-child filiation.",
        "ar": "التكفل القانوني بطفل قاصر دون إنشاء نسب.",
    },
    "assignation": {
        "fr": "Acte par lequel une partie fait citer l'autre devant une juridiction.",
        "en": "The document by which a party summons the other before a court.",
        "ar": "إجراء يتم به استدعاء الطرف الآخر أمام الجهة القضائية.",
    },
    "appel": {
        "fr": "Voie de recours permettant de faire réexaminer une décision par la juridiction supérieure.",
        "en": "An appeal, asking a higher court to review a decision.",
        "ar": "طعن يعرض القرار على الجهة القضائية الأعلى.",
    },
    "cassation": {
        "fr": "Recours devant la Cour suprême pour erreur de droit ou vice de procédure.",
        "en": "Review by the Supreme Court for an error of law or procedural defect.",
        "ar": "طعن أمام المحكمة العليا لخطأ في تطبيق القانون أو عيب في الإجراءات.",
    },
}

_GLOSSARY_KEYS = sorted(GLOSSARY, key=len, reverse=True)


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------


def _fold(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = (
        text.replace("’", "'")
        .replace("‘", "'")
        .replace("–", "-")
        .replace("—", "-")
        .replace("\u00a0", " ")
    )
    return re.sub(r"\s+", " ", text).strip().lower()


def _data_root() -> Path:
    base = (
        (os.environ.get("OSTADE_DATA_DIR") or "").strip()
        or (os.environ.get("MIZAN_DATA_DIR") or "").strip()
        or os.path.join(os.getcwd(), "data")
    )
    try:
        from app.core.config import settings

        base = (settings.DATA_DIR or "").strip() or base
    except Exception:
        pass
    root = Path(base) / "legal_cache"
    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError:
        root = Path(tempfile.gettempdir()) / "ostade-legal-cache"
        root.mkdir(parents=True, exist_ok=True)
    return root


def _cache_path(code_key: str, part_index: int) -> Path:
    return _data_root() / f"{code_key}-{part_index}.txt"


def _seed_path(code_key: str, part_index: int) -> Path:
    return SEED_DIR / f"{code_key}-{part_index}.txt"


def _html_to_text(data: bytes, content_type: str = "") -> str:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("windows-1252", errors="replace")
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", text)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</(p|div|li|tr|h[1-6])>", "\n", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html_module.unescape(text)
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()


def _pdf_to_text(data: bytes) -> str:
    try:
        import fitz  # PyMuPDF

        document = fitz.open(stream=data, filetype="pdf")
        pages = [page.get_text("text") or "" for page in document]
        document.close()
        return "\n".join(pages).strip()
    except Exception:
        return ""


async def _fetch(url: str) -> str:
    try:
        async with httpx.AsyncClient(
            timeout=FETCH_TIMEOUT, follow_redirects=True, max_redirects=4
        ) as client:
            response = await client.get(
                url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"}
            )
    except Exception:
        return ""
    if response.status_code >= 400 or not response.content:
        return ""
    body = response.content
    if body[:4] == b"%PDF" or url.lower().endswith(".pdf"):
        text = _pdf_to_text(body)
    else:
        text = _html_to_text(body, response.headers.get("content-type", ""))
    text = text[:MAX_CACHE_CHARS]
    return text if len(text) > 800 else ""


async def _code_text(
    code: Dict[str, Any], part_index: int, fast: bool = False
) -> str:
    """Return the text of one part, from disk, the shipped seed, or the web."""
    if not code.get("parts") or part_index < 0 or part_index >= len(code["parts"]):
        return ""
    part = code["parts"][part_index]
    path = _cache_path(code["key"], part_index)
    try:
        if path.is_file() and (
            time.time() - path.stat().st_mtime < CACHE_DAYS * 86400
        ):
            cached = path.read_text(encoding="utf-8")
            if len(cached) > 800:
                return cached
    except OSError:
        pass
    seed = _seed_path(code["key"], part_index)
    try:
        if seed.is_file():
            text = seed.read_text(encoding="utf-8")
            if len(text) > 800:
                return text
    except OSError:
        pass
    if fast:
        return ""
    urls = [part["url"]]
    if part.get("fallback"):
        urls.append(part["fallback"])
    for url in urls:
        text = await _fetch(url)
        if not text:
            continue
        try:
            path.write_text(text, encoding="utf-8")
        except OSError:
            pass
        return text
    return ""


# ---------------------------------------------------------------------------
# Citation parsing
# ---------------------------------------------------------------------------

_ARTICLE_RE = re.compile(
    r"(?:\b(?:articles?|art(?:icle)?\.?|aticles?|aticle|articel|articl|aricles?|aricle|artcles?|artcles?|artcle)\s*(?:n[°o]\.?\s*)?"
    r"|(?:المادة|المادّة|مادّة|ماده|مادة)\s*(?:رقم\s*)?)"
    r"(\d{1,4})\s*(bis|ter|quater)?",
    re.IGNORECASE,
)


def _code_for_text(text: str) -> Optional[Dict[str, Any]]:
    folded = _fold(text)
    best: Optional[Tuple[float, Dict[str, Any]]] = None
    for code in CODES:
        for alias in code["aliases"]:
            needle = _fold(alias)
            index = folded.find(needle)
            if index < 0:
                continue
            # Prefer an established curated code when an alias is equally
            # specific; the generated corpus aliases only add coverage.
            score = (
                float(len(needle))
                + (0.1 if code["consolidated"] else 0.0)
                + (0.25 if not code.get("corpus") else 0.0)
            )
            if best is None or score > best[0]:
                best = (score, code)
        for instrument in code["instruments"]:
            if re.search(
                r"(?<![\d])" + re.escape(_fold(instrument)) + r"(?![\d])", folded
            ):
                score = (
                    float(len(instrument))
                    + 5.0
                    + (0.25 if not code.get("corpus") else 0.0)
                )
                if best is None or score > best[0]:
                    best = (score, code)
    return best[1] if best else None


def parse_citation(question: str) -> Optional[Dict[str, Any]]:
    """Return ``{code, article, suffix, raw}`` for a statutory citation."""
    text = str(question or "")
    if not text.strip():
        return None
    match = _ARTICLE_RE.search(text)
    if not match:
        return None
    code = _code_for_text(text)
    if code is None:
        # Without a named code an article number is ambiguous (article 446
        # exists in several codes), so this is left to normal research.
        return None
    return {
        "code": code["key"],
        "article": match.group(1),
        "suffix": (match.group(2) or "").lower(),
        "raw": match.group(0).strip(),
    }


# ---------------------------------------------------------------------------
# Article extraction
# ---------------------------------------------------------------------------

_ANCHOR_RE = re.compile(
    r"^\s*(?:art(?:icle)?\.?)\s*:?\s*(\d{1,4})\s*(bis|ter|quater)?\s*"
    r"(?:[.\-–—:)]|\s|$)",
    re.IGNORECASE,
)
_PAGE_NOISE = re.compile(
    r"^(?:\d{1,4}|page\s*\d+.*|journal officiel.*|joradp.*|"
    r"loi n[°o]\s*\d+[-/]\d+.*|\(?\d+\)?|"
    r"art(?:icle)?\.?\s*\d{1,4})[.:]?$",
    re.IGNORECASE,
)
# Running headers that got glued to the last line of a paragraph.
_TRAILING_HEADER = re.compile(
    r"\s+Art(?:icle)?\.?\s*\d{1,4}\s*$",
)


def _clean_lines(raw_lines: Sequence[str]) -> List[str]:
    """Rebuild readable paragraphs from PDF lines."""
    output: List[str] = []
    current = ""
    for raw in raw_lines:
        line = re.sub(r"[ \t\u00a0]+", " ", str(raw or "")).strip()
        if not line or _PAGE_NOISE.match(line):
            continue
        if re.fullmatch(r"[\s_]{6,}", line):
            # Footnote separator: keep it as its own line so the caller can
            # split the article body from the amendment history.
            if current:
                output.append(current.strip())
                current = ""
            output.append(line)
            continue
        is_bullet = bool(
            re.match(r"^(?:[-•–—]|\d{1,2}\s*[-–)]|[a-z]\))\s+", line, re.I)
        )
        if is_bullet:
            if current:
                output.append(current.strip())
            current = line
        elif not current:
            current = line
        elif current.endswith(("-", "–", "—")):
            current = current[:-1] + line
        elif (
            current.endswith((".", "!", "?"))
            and len(current) > 40
            and line[:1].isupper()
        ):
            # A PDF line that starts with a capital after a finished sentence
            # begins a new paragraph, not a wrapped line.
            output.append(current.strip())
            current = line
        else:
            current = f"{current} {line}"
    if current:
        output.append(current.strip())
    cleaned: List[str] = []
    for line in output:
        if len(line) > 80:
            line = _TRAILING_HEADER.sub("", line).strip()
        if len(line) > 1:
            cleaned.append(line)
    return cleaned


def extract_article(
    text: str, number: str, suffix: str = ""
) -> Optional[Dict[str, Any]]:
    """Return the exact article block for ``number`` from a code's text."""
    lines = str(text or "").splitlines()
    anchors: List[Tuple[int, str, str]] = []
    for index, line in enumerate(lines):
        match = _ANCHOR_RE.match(line)
        if match:
            anchors.append((index, match.group(1), (match.group(2) or "").lower()))
    if not anchors:
        return None

    wanted = str(number)
    chosen: Optional[Tuple[int, str, str]] = None
    for anchor in anchors:
        if anchor[1] == wanted and anchor[2] == (suffix or "").lower():
            chosen = anchor
            break
    if chosen is None:
        for anchor in anchors:
            if anchor[1] == wanted:
                chosen = anchor
                break
    if chosen is None:
        return None

    start = chosen[0]
    end = len(lines)
    for index, anchor_number, anchor_suffix in anchors:
        if index <= start:
            continue
        try:
            value = int(anchor_number)
        except ValueError:
            continue
        if value > int(wanted) or (value == int(wanted) and anchor_suffix != suffix):
            end = index
            break
    end = min(end, start + 120)

    block = _clean_lines(lines[start:end])
    if not block:
        return None
    # Consolidated editions put amendment history under a line of underscores.
    # It is not part of the article, so keep it separately.
    separator = next(
        (
            index
            for index, line in enumerate(block)
            if re.fullmatch(r"[\s_—–-]{6,}", line) and "_" in line
        ),
        None,
    )
    notes = ""
    if separator is not None:
        notes = "\n".join(block[separator + 1 :]).strip()[:1200]
        block = block[:separator]
        if not block:
            return None
    body = "\n".join(block)[:3000]
    first = block[0]
    anchor = _ANCHOR_RE.match(first)
    head = first[anchor.end() :] if anchor else first
    head = head.lstrip(" .-–—:)]").strip()[:200]
    lowered = _fold(body)
    repealed = bool(re.search(r"\babrog", lowered[:220]))
    amended = bool(
        re.search(r"\((?:modifi|ordonnance|loi|nouveau|nouvelle)\b", lowered[:400])
        or "modifie par" in lowered
        or re.search(r"\bmodifi", _fold(notes))
    )
    cross = sorted(
        {
            int(value)
            for value in re.findall(r"\barticles?\s+(\d{1,4})", lowered)
            if value.isdigit() and value != wanted
        }
    )
    return {
        "number": wanted,
        "suffix": suffix,
        "heading": head or f"Article {wanted}",
        "text": body,
        "notes": notes,
        "repealed": repealed,
        "amended": amended,
        "cross_refs": [str(value) for value in cross][:5],
    }


# ---------------------------------------------------------------------------
# Public lookup
# ---------------------------------------------------------------------------


def _part_index_for(code: Dict[str, Any], number: str) -> int:
    if not code.get("parts"):
        return 0
    try:
        value = int(number)
    except (TypeError, ValueError):
        value = 0
    for index, part in enumerate(code["parts"]):
        if int(part["start"]) <= value <= int(part["end"]):
            return index
    # Nearest part: a citation just outside a range is usually a typo or a
    # later amendment, and the declared ranges are generous.
    return min(
        range(len(code["parts"])),
        key=lambda index: min(
            abs(value - int(code["parts"][index]["start"])),
            abs(value - int(code["parts"][index]["end"])),
        ),
    )


async def lookup(
    question: str,
    lang: str = "en",
    fast: bool = False,
    country: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Resolve a citation in ``question`` to the exact article, or ``None``."""
    if country:
        code = str(country).strip().upper()
        if code not in ("DZ", "DZA", "ALGERIA", "ALGÉRIE", "الجزائر"):
            return None
    citation = parse_citation(question)
    if not citation:
        return None
    code = _BY_KEY.get(citation["code"])
    if not code:
        return None
    # The bundled corpus is checked first: it holds the full text of 36 laws in
    # Arabic and French, resolves offline, and cannot be confused with a
    # foreign-code page.  The canonical download path stays as a fallback.
    bundled = corpus_lookup(
        code["key"], citation["article"], citation["suffix"], lang
    )
    if bundled:
        return bundled
    part_index = _part_index_for(code, citation["article"])
    if not code.get("parts"):
        return None
    text = await _code_text(code, part_index, fast=fast)
    if not text:
        return None
    article = extract_article(text, citation["article"], citation["suffix"])
    if not article:
        return None
    part = code["parts"][part_index]
    return {
        "code": code,
        "citation": citation,
        "part_index": part_index,
        "part": part,
        "article": article,
        "url": part["url"],
        "language": lang,
    }


# ---------------------------------------------------------------------------
# Answer writing
# ---------------------------------------------------------------------------

_COPY = {
    "fr": {
        "provides": "L'article {number} du {code} dispose :",
        "repealed": "L'article {number} du {code} a été **abrogé**.",
        "terms": "Termes de l'article",
        "notes": "À retenir",
        "history": "Historique des modifications (texte source)",
        "unchanged": "Version en vigueur dans le texte consolidé consulté.",
        "amended": "Cette version comporte des notes de modification.",
        "cross": "L'article renvoie aux articles {numbers}.",
        "source": "Source",
        "not_consolidated": (
            "La copie disponible reproduit le texte de 1975 et peut ne pas "
            "intégrer les modifications ultérieures : vérifiez le Journal officiel."
        ),
        "official": "texte consolidé officiel",
        "reference": "texte consolidé (copie de référence)",
        "verify": (
            "Orientation générale, pas un conseil juridique. Vérifiez le texte "
            "consolidé au Journal officiel avant de vous en prévenir."
        ),
        "arabic_note": "",
    },
    "en": {
        "provides": "Article {number} of the {code} provides:",
        "repealed": "Article {number} of the {code} has been **repealed**.",
        "terms": "Terms in this article",
        "notes": "Points to note",
        "history": "Amendment history (source text)",
        "unchanged": "Version in force in the consolidated text consulted.",
        "amended": "This version carries amendment notes.",
        "cross": "The article cross-refers to article(s) {numbers}.",
        "source": "Source",
        "not_consolidated": (
            "The available copy reproduces the 1975 text and may not include later "
            "amendments: check the Official Journal."
        ),
        "official": "official consolidated text",
        "reference": "consolidated text (reference copy)",
        "verify": (
            "General orientation, not legal advice. Verify the consolidated text in "
            "the Official Journal before relying on it."
        ),
        "arabic_note": "",
    },
    "ar": {
        "provides": "تنص المادة {number} من {code} على ما يلي:",
        "repealed": "المادة {number} من {code} **ملغاة**.",
        "terms": "مصطلحات المادة",
        "notes": "ملاحظات",
        "history": "تاريخ التعديلات (النص المصدر)",
        "unchanged": "النسخة السارية في النص الموحد المعتمد.",
        "amended": "تتضمن هذه النسخة إشارات إلى تعديلات.",
        "cross": "تحيل المادة إلى المواد {numbers}.",
        "source": "المصدر",
        "not_consolidated": (
            "النسخة المتاحة تعيد نص سنة 1975 وقد لا تتضمن التعديلات اللاحقة: "
            "راجع الجريدة الرسمية."
        ),
        "official": "النص الموحد الرسمي",
        "reference": "نص موحد (نسخة مرجعية)",
        "verify": (
            "إرشاد عام وليس استشارة قانونية. تحقق من النص الموحد في الجريدة "
            "الرسمية قبل الاعتماد عليه."
        ),
        "arabic_note": (
            "النص الرسمي المتاح باللغة الفرنسية؛ النسخة العربية تنشر في الجريدة الرسمية."
        ),
    },
}

_CODE_LABEL = {
    "fr": lambda code: code["titles"]["fr"],
    "en": lambda code: code["titles"]["en"],
    "ar": lambda code: code["titles"]["ar"],
}

_TITLE_LABEL = {"fr": "Article", "en": "Article", "ar": "المادة"}


def _glosses(article_text: str, lang: str, limit: int = 5) -> List[str]:
    folded = _fold(article_text)
    ordered: List[Tuple[int, str]] = []
    for key in _GLOSSARY_KEYS:
        needle = _fold(key)
        if not needle:
            continue
        match = re.search(r"(?<![\w])" + re.escape(needle) + r"(?![\w])", folded)
        if match:
            ordered.append((match.start(), key))
    ordered.sort()
    lines: List[str] = []
    seen = set()
    for _index, key in ordered:
        if key in seen:
            continue
        seen.add(key)
        gloss = GLOSSARY[key].get(lang) or GLOSSARY[key]["en"]
        lines.append(f"- **{key}** — {gloss}")
        if len(lines) >= limit:
            break
    return lines


def compose(found: Dict[str, Any], lang: str = "en") -> Dict[str, Any]:
    """Build a deterministic answer that leads with the exact article."""
    lang = lang if lang in ("ar", "fr", "en") else "en"
    copy = _COPY[lang]
    code = found["code"]
    article = found["article"]
    number = article["number"] + (article["suffix"] or "")
    code_label = _CODE_LABEL[lang](code)
    instrument = code["instrument"].get(lang) or code["instrument"]["en"]
    publisher = code["publisher"].get(lang) or code["publisher"]["en"]

    parts: List[str] = []
    title = f"**{_TITLE_LABEL[lang]} {number} — {code_label}**"
    parts.append(title)
    parts.append(f"*{instrument}*")

    if article["repealed"]:
        parts.append(copy["repealed"].format(number=number, code=code_label))
    else:
        parts.append(copy["provides"].format(number=number, code=code_label))

    quoted = "\n".join(f"> {line}" for line in article["text"].splitlines())
    parts.append(quoted)

    glosses = _glosses(article["text"], lang)
    if glosses:
        parts.append(f"**{copy['terms']}**")
        parts.append("\n".join(glosses))

    notes: List[str] = []
    if article["repealed"]:
        notes.append(copy["repealed"].format(number=number, code=code_label))
    elif article["amended"]:
        notes.append(copy["amended"])
    else:
        notes.append(copy["unchanged"])
    if article["cross_refs"]:
        notes.append(
            copy["cross"].format(numbers=", ".join(article["cross_refs"]))
        )
    if not code["consolidated"]:
        notes.append(copy["not_consolidated"])
    if notes:
        parts.append(f"**{copy['notes']}**")
        parts.append("\n".join(f"- {note}" for note in notes))

    if article.get("notes"):
        parts.append(f"**{copy['history']}**")
        parts.append(article["notes"])

    quality = copy["official"] if code["official"] else copy["reference"]
    parts.append(f"**{copy['source']}** — {publisher} ({quality}) — {found['url']}")
    if found.get("reference_copy"):
        parts.append(
            "**Reference provenance:** bundled text; not a substitute for the authenticated "
            "Official Gazette. Official-Gazette verification: https://www.joradp.dz/"
        )
    if lang == "ar":
        parts.append(copy["arabic_note"])
    parts.append(copy["verify"])

    answer = "\n\n".join(part for part in parts if part)
    return {
        "language": lang,
        "answer": answer,
        "understanding": "",
        "confidence": 0.93 if code["consolidated"] else 0.8,
        "confidence_level": "high" if code["consolidated"] else "medium",
        "topics": [],
        "citations": [
            {
                "id": "statute",
                "title": f"{code_label} — {'Article' if lang != 'ar' else 'المادة'} {number}",
                "source": publisher,
                "url": found["url"],
            }
        ],
        "follow_ups": [],
        "actions": [],
        "disclaimer": copy["verify"],
        "engine": "statute",
        "statute": {
            "code": code["key"],
            "article": number,
            "url": found["url"],
        },
    }


def key_points(found: Dict[str, Any], lang: str = "en", limit: int = 6) -> List[str]:
    """The article's own operative sentences, for research key points."""
    lang = lang if lang in ("ar", "fr", "en") else "en"
    article = found["article"]
    number = article["number"] + (article["suffix"] or "")
    code_label = _CODE_LABEL[lang](found["code"])
    points = [f"**{code_label}, art. {number}** — {article['heading']}"]
    for line in article["text"].splitlines()[1:]:
        cleaned = line.strip(" -•–—")
        if len(cleaned) >= 8:
            points.append(cleaned)
        if len(points) >= limit:
            break
    return points


def as_source(found: Dict[str, Any], lang: str = "en") -> Dict[str, Any]:
    """A research-dossier source entry holding the exact article."""
    code = found["code"]
    lang = lang if lang in ("ar", "fr", "en") else "en"
    code_label = _CODE_LABEL[lang](code)
    number = found["article"]["number"] + (found["article"]["suffix"] or "")
    publisher = code["publisher"].get(lang) or code["publisher"]["en"]
    instrument = code["instrument"].get(lang) or code["instrument"]["en"]
    body = (
        f"{code_label} — {'Article' if lang != 'ar' else 'المادة'} {number}\n"
        f"{instrument}\n\n{found['article']['text']}"
    )
    return {
        "url": found["url"],
        "requested_url": found["url"],
        "title": (
            f"{code_label} — article {number}"
            if lang != "ar"
            else f"{code_label} — المادة {number}"
        ),
        "snippet": "",
        "domain": "commerce.gov.dz" if code["key"] == "commerce" else "",
        "source_id": f"statute_{code['key']}",
        "source_name": publisher,
        "category": "legislation",
        "official": bool(code["official"]),
        "curated": True,
        "kind": "text",
        "content_type": "text/plain",
        "size": 0,
        "chars": len(body),
        "file": "",
        "excerpt": body[:2400],
        "text": body,
        "order": 0,
        "fetched_at": "",
        "statute": True,
    }


def context_block(found: Any, lang: str = "en") -> str:
    """Prompt block presenting the article(s) as the governing provision."""
    if isinstance(found, (list, tuple)):
        return "\n\n".join(context_block(item, lang) for item in found if item)
    code = found["code"]
    number = found["article"]["number"] + (found["article"]["suffix"] or "")
    code_label = _CODE_LABEL.get(lang, _CODE_LABEL["en"])(code)
    instrument = code["instrument"].get(lang) or code["instrument"]["en"]
    status = "repealed" if found["article"]["repealed"] else (
        "amended" if found["article"]["amended"] else "in force"
    )
    if not code["consolidated"]:
        status += "; copy not consolidated"
    block = (
        f"### {code_label} — Article {number}\n"
        f"Instrument: {instrument}\n"
        f"URL: {found['url']}\n"
        f"Status: {status}\n"
        f"TEXT:\n{found['article']['text']}"
    )
    if found["article"].get("notes"):
        block += f"\nAMENDMENT NOTES:\n{found['article']['notes']}"
    return block


def is_foreign_code_url(url: str) -> bool:
    """True for statute sites of other countries (noise for Algerian law)."""
    host = (url or "").split("://")[-1].split("/")[0].lower()
    return any(host == name or host.endswith("." + name) for name in _FOREIGN_CODE_HOSTS)
