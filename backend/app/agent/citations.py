"""Verify the statutory references found in a judgment or contract.

Kanonix exposes a "vérification des références" tool: give it a decision or a
contract and it reports, article by article, whether the cited provision is in
force, amended or repealed.  Ostade already downloads and extracts exact
articles in :mod:`app.agent.legal_refs`; this module adds the multi-reference
layer on top of that grounded data so the check works without a language model.

Design rules:

* an article that cannot be resolved to a consolidated text is reported as
  **unverified**, never as repealed or non-existent;
* the code is inferred from the words nearest each article number, so a text
  that mixes codes ("art. 446 du code de commerce … art. 446 du code pénal")
  is checked against the right instrument for each number;
* every reported item carries the real publisher URL and the quoted text.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from app.agent import legal_refs

# Phrases that make the intent explicit even when only one article is cited.
_VERIFY_PATTERNS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"verifi(?:er|ez|e|ons) (?:les |cette |ces |la )?(?:references?|citations?|articles?|dispositions?)",
        r"verification (?:des |de |du )?(?:references?|citations?|articles?)",
        r"verify (?:these |the |this )?(?:citations?|references?|articles?|provisions?)",
        r"check (?:these |the )?(?:citations?|references?|articles?)",
        r"reference check|citation check",
        r"تحقق (?:من |في )?(?:الإحالات|المراجع|المواد|النصوص|الاسناد)",
        r"التحقق من الإحالات|مدى سريان|سارية ام ملغاة|ساري ام ملغي",
        r"هل (?:هذه |ال)?(?:مواد|إحالات) سارية",
        r"articles? [^.]{0,80}(?:en vigueur|abroge|modifie)",
    )
)

_STATUS_LABEL = {
    "in_force": {"ar": "سارية", "fr": "en vigueur", "en": "in force"},
    "amended": {"ar": "معدَّلة", "fr": "modifiée", "en": "amended"},
    "repealed": {"ar": "ملغاة", "fr": "abrogée", "en": "repealed"},
    "unverified": {"ar": "تعذّر التحقّق", "fr": "non vérifiée", "en": "unverified"},
}

_COPY = {
    "ar": {
        "title": "التحقق من الإحالات القانونية",
        "checked": "تم فحص {count} إحالة",
        "verified": "تحقّقنا من {count} مادة في النصوص المرجعية",
        "unverified": "تعذّر التحقق من {count} مادة؛ لا يعني ذلك أنها غير موجودة",
        "source": "المصدر",
        "note": "ملاحظة",
        "verify": "هذه إحاطة عامة وليست استشارة قانونية. راجع النص الموحد في الجريدة الرسمية قبل الاعتماد على أي مادة.",
        "key": "النقاط الرئيسية",
    },
    "fr": {
        "title": "Vérification des références légales",
        "checked": "{count} référence(s) examinée(s)",
        "verified": "{count} article(s) vérifié(s) dans les textes de référence",
        "unverified": "{count} article(s) non vérifié(s) ; cela ne signifie pas qu'ils n'existent pas",
        "source": "Source",
        "note": "Note",
        "verify": "Ceci est une orientation générale, pas une consultation juridique. Vérifiez le texte consolidé au Journal officiel avant de vous appuyer sur un article.",
        "key": "Points clés",
    },
    "en": {
        "title": "Legal citation check",
        "checked": "{count} reference(s) examined",
        "verified": "{count} article(s) verified against reference texts",
        "unverified": "{count} article(s) could not be verified; this does not mean they do not exist",
        "source": "Source",
        "note": "Note",
        "verify": "General orientation, not legal advice. Verify the consolidated text in the Official Journal before relying on any article.",
        "key": "Key points",
    },
}


def wants_verification(text: str) -> bool:
    """True when the message explicitly asks for a reference check."""
    folded = legal_refs._fold(text)
    return any(pattern.search(folded) for pattern in _VERIFY_PATTERNS)


def _code_mentions(text: str) -> List[Tuple[int, int, Dict[str, Any]]]:
    """Positions of every known code name/instrument number in ``text``.

    Both the article matches and these mentions are located on the *folded*
    string, so their offsets are directly comparable.
    """
    mentions: List[Tuple[int, int, Dict[str, Any]]] = []
    folded = legal_refs._fold(text)
    for code in legal_refs.CODES:
        needles = set()
        for alias in code["aliases"]:
            needle = legal_refs._fold(alias)
            if len(needle) >= 4:
                needles.add(needle)
        for instrument in code["instruments"]:
            needle = legal_refs._fold(instrument)
            if len(needle) >= 4:
                needles.add(needle)
        for needle in needles:
            start = 0
            while True:
                index = folded.find(needle, start)
                if index < 0:
                    break
                mentions.append((index, len(needle), code))
                start = index + len(needle)
    mentions.sort(key=lambda item: (item[0], -item[1]))
    return mentions


def parse_references(text: str) -> List[Dict[str, Any]]:
    """Return ``[{code, article, suffix, raw}]`` for each grounded citation.

    An article number without a recognisable Algerian code name nearby is
    skipped: "article 446" on its own is ambiguous across codes.
    """
    folded = legal_refs._fold(text)
    mentions = _code_mentions(text)
    if not folded or not mentions:
        return []
    references: List[Dict[str, Any]] = []
    seen = set()
    for match in legal_refs._ARTICLE_RE.finditer(folded):
        position = match.start()
        # "article 446 du code de commerce" / "المادة 446 من قانون التجارة"
        # name the code *after* the number, so a following name wins over a
        # preceding one from an earlier clause in the same document.
        after = [
            item for item in mentions if item[0] >= position and item[0] - position <= 90
        ]
        before = [
            item
            for item in mentions
            if item[0] + item[1] <= position and position - (item[0] + item[1]) <= 90
        ]
        pool = after or before
        best: Optional[Tuple[int, int, Dict[str, Any]]] = None
        for start, length, code in pool:
            distance = (
                start - position if start >= position else position - (start + length)
            )
            # Nearest name, then the more specific one.
            score = (distance, -length)
            if best is None or score < best[:2]:
                best = (score[0], score[1], code)
        if best is None:
            continue
        code = best[2]
        number = match.group(1)
        suffix = (match.group(2) or "").lower()
        key = (code["key"], number, suffix)
        if key in seen:
            continue
        seen.add(key)
        references.append(
            {
                "code": code["key"],
                "article": number,
                "suffix": suffix,
                "raw": match.group(0).strip(),
            }
        )
    return references


async def verify(
    text: str, lang: str = "en", fast: bool = False
) -> Optional[Dict[str, Any]]:
    """Check every identifiable citation in ``text`` against consolidated law."""
    references = parse_references(text)
    if not references:
        return None
    lang = lang if lang in ("ar", "fr", "en") else "en"
    items: List[Dict[str, Any]] = []
    verified = 0
    for reference in references:
        code = legal_refs._BY_KEY.get(reference["code"])
        if not code:
            continue
        number = reference["article"]
        suffix = reference["suffix"]
        label = number + (f" {suffix}" if suffix else "")
        base_item: Dict[str, Any] = {
            "code": code["key"],
            "code_title": code["titles"].get(lang) or code["titles"]["en"],
            "article": label,
            "citation": reference["raw"],
            "status": "unverified",
            "status_label": _STATUS_LABEL["unverified"][lang],
            "text": "",
            "notes": "",
            "url": ((code.get("parts") or [{}])[0].get("url") or "https://www.joradp.dz/"),
            "publisher": code["publisher"].get(lang) or code["publisher"]["en"],
        }
        # Reuse the exact-article lookup: it applies the disk cache and the
        # shipped seeds, so verification is instant for bundled codes.
        query = f"article {number} {suffix} {code['aliases'][0]}".strip()
        found = await legal_refs.lookup(query, lang, fast=fast, country="DZ")
        if found:
            article = found["article"]
            if article["repealed"]:
                status = "repealed"
            elif article["amended"]:
                status = "amended"
            else:
                status = "in_force"
            base_item.update(
                {
                    "status": status,
                    "status_label": _STATUS_LABEL[status][lang],
                    "text": article["text"][:900],
                    "notes": article["notes"][:400],
                    "heading": article["heading"],
                    "url": found["url"],
                    "consolidated": bool(code["consolidated"]),
                }
            )
            verified += 1
        items.append(base_item)
    if not items:
        return None
    return {
        "items": items,
        "count": len(items),
        "verified": verified,
        "unverified": len(items) - verified,
        "explicit": wants_verification(text),
        "language": lang,
    }


def compose(report: Dict[str, Any], lang: str = "en") -> Dict[str, Any]:
    """Build the deterministic answer shown to the member."""
    lang = lang if lang in ("ar", "fr", "en") else "en"
    copy = _COPY[lang]
    items = report.get("items") or []
    lines: List[str] = [f"**{copy['title']}**", ""]
    for item in items:
        article_label = "المادة" if lang == "ar" else "Article"
        lines.append(
            f"- **{item['code_title']} — {article_label} {item['article']}** — "
            f"{item['status_label']}"
        )
        if item.get("text"):
            quote = " ".join(item["text"].split())
            lines.append(f"  > {quote[:520]}")
        else:
            lines.append(f"  - {copy['note']}: {copy['unverified'].format(count=1)}")
        lines.append(f"  - {copy['source']}: {item['publisher']} — {item['url']}")
    lines.extend(
        [
            "",
            copy["checked"].format(count=report.get("count", len(items))),
            copy["verified"].format(count=report.get("verified", 0)),
        ]
    )
    if report.get("unverified"):
        lines.append(copy["unverified"].format(count=report["unverified"]))
    lines.extend(["", copy["verify"]])
    citations = [
        {
            "id": f"cite_{index}",
            "title": (
                f"{item['code_title']} — "
                f"{'المادة' if lang == 'ar' else 'Art.'} {item['article']}"
            ),
            "source": item["publisher"],
            "url": item["url"],
        }
        for index, item in enumerate(items, start=1)
    ]
    total = max(1, report.get("count", len(items)))
    ratio = report.get("verified", 0) / total
    return {
        "answer": "\n".join(lines),
        "language": lang,
        "confidence": 0.94 if ratio >= 0.8 else (0.72 if ratio > 0 else 0.55),
        "confidence_level": "high" if ratio >= 0.8 else "medium",
        "topics": [],
        "actions": [],
        "citations": citations,
        "follow_ups": [],
        "disclaimer": copy["verify"],
        "engine": "citations",
        "verification": {
            "count": report.get("count", len(items)),
            "verified": report.get("verified", 0),
            "statuses": [item["status"] for item in items],
        },
    }


def key_points(report: Dict[str, Any], lang: str = "en", limit: int = 8) -> List[str]:
    """Short per-article status lines for a deep-research dossier."""
    lang = lang if lang in ("ar", "fr", "en") else "en"
    points: List[str] = []
    for item in report.get("items") or []:
        line = f"**{item['code_title']} — {item['article']}** — {item['status_label']}"
        if item.get("notes"):
            line += f" — {item['notes'].splitlines()[0][:120]}"
        points.append(line)
        if len(points) >= limit:
            break
    return points
