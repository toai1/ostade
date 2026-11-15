"""Country and jurisdiction resolution for Ostade.

The curated law base in :mod:`app.agent.knowledge` covers Algeria only. A member
whose profile says another country is answered from live web sources, clearly
labelled, so the assistant never invents a foreign statute.

Resolution order, which is what "search their country unless they specify" means:

1. a country named in the question itself (highest priority);
2. the country on the member's profile (the jurisdiction chosen at sign-up);
3. :data:`DEFAULT_CODE` (Algeria), the only curated base.

Nothing here performs network calls; it only maps names to ISO codes and
produces the wording used in prompts and answer headers.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, Optional

DEFAULT_CODE = "DZ"

#: Countries offered at registration in the frontend, keyed by ISO 3166-1 alpha-2.
#: ``curated`` marks the only country with a checked legal base on this device.
COUNTRIES: Dict[str, Dict[str, Any]] = {
    "DZ": {
        "name": {"en": "Algeria", "fr": "Algérie", "ar": "الجزائر"},
        "curated": True,
    },
    "MA": {"name": {"en": "Morocco", "fr": "Maroc", "ar": "المغرب"}, "curated": False},
    "TN": {"name": {"en": "Tunisia", "fr": "Tunisie", "ar": "تونس"}, "curated": False},
    "EG": {"name": {"en": "Egypt", "fr": "Égypte", "ar": "مصر"}, "curated": False},
    "JO": {"name": {"en": "Jordan", "fr": "Jordanie", "ar": "الأردن"}, "curated": False},
    "LB": {"name": {"en": "Lebanon", "fr": "Liban", "ar": "لبنان"}, "curated": False},
    "SA": {
        "name": {"en": "Saudi Arabia", "fr": "Arabie saoudite", "ar": "السعودية"},
        "curated": False,
    },
    "AE": {
        "name": {"en": "United Arab Emirates", "fr": "Émirats arabes unis", "ar": "الإمارات"},
        "curated": False,
    },
    "QA": {"name": {"en": "Qatar", "fr": "Qatar", "ar": "قطر"}, "curated": False},
    "KW": {"name": {"en": "Kuwait", "fr": "Koweït", "ar": "الكويت"}, "curated": False},
    "FR": {"name": {"en": "France", "fr": "France", "ar": "فرنسا"}, "curated": False},
    "BE": {"name": {"en": "Belgium", "fr": "Belgique", "ar": "بلجيكا"}, "curated": False},
    "GB": {
        "name": {"en": "United Kingdom", "fr": "Royaume-Uni", "ar": "المملكة المتحدة"},
        "curated": False,
    },
    "US": {
        "name": {"en": "United States", "fr": "États-Unis", "ar": "الولايات المتحدة"},
        "curated": False,
    },
    "CA": {"name": {"en": "Canada", "fr": "Canada", "ar": "كندا"}, "curated": False},
}

#: Extra spellings people actually type — including adjectives ("marocaine",
#: "Algerian") and capitals — folded to the code above. Codes themselves are
#: deliberately not used for detection: "be", "ca" and "us" are ordinary words.
EXTRA_ALIASES: Dict[str, tuple] = {
    "DZ": (
        "algerie", "algeria", "dz", "algiers", "alger", "algerian", "algerien", "algerienne",
        "جزائري", "جزائرية",
    ),
    "MA": ("maroc", "morocco", "moroccan", "rabat", "marocain", "marocaine", "مغربي", "مغربية"),
    "TN": ("tunisie", "tunisia", "tunisian", "tunis", "tunisien", "tunisienne", "تونسي", "تونسية"),
    "EG": (
        "egypte", "egypt", "egyptian", "cairo", "le caire", "egyptien", "egyptienne",
        "مصري", "مصرية",
    ),
    "JO": (
        "jordanie", "jordan", "jordanian", "amman", "jordanien", "jordanienne",
        "أردني", "أردنية",
    ),
    "LB": (
        "liban", "lebanon", "lebanese", "beyrouth", "beirut", "libanais", "libanaise",
        "لبناني", "لبنانية",
    ),
    "SA": (
        "ksa", "saudi", "arabie saoudite", "saoudite", "saoudien", "saoudienne", "riyadh",
        "سعودي", "سعودية", "المملكة العربية السعودية",
    ),
    "AE": (
        "uae", "u.a.e.", "emirates", "emirats", "dubai", "abu dhabi", "emirati", "emirat",
        "emiratie", "إماراتي", "إماراتية", "الإمارات العربية المتحدة",
    ),
    "QA": ("qatar", "doha", "qatari", "qatarien", "قطري", "قطرية"),
    "KW": (
        "koweit", "kuwait", "kuwaiti", "koweitien", "koweitienne", "كويتي", "كويتية",
    ),
    "FR": ("france", "french", "paris", "francais", "francaise", "فرنسي", "فرنسية"),
    "BE": (
        "belgique", "belgium", "belgian", "bruxelles", "brussels", "belge",
        "بلجيكي", "بلجيكية",
    ),
    "GB": (
        "uk", "united kingdom", "great britain", "britain", "england", "london", "british",
        "royaume uni", "britannique", "بريطاني", "بريطانية", "بريطانيا",
    ),
    "US": (
        "usa", "u.s.a.", "u.s.", "united states of america", "etats unis", "america",
        "american", "americain", "americaine", "أمريكي", "أمريكية", "أمريكا",
    ),
    "CA": ("canada", "canadian", "ottawa", "canadien", "canadienne", "كندي", "كندية"),
}

#: Values the registration form can send that mean "not a country".
_EMPTY_VALUES = {"", "other", "autre", "اخرى", "أخرى", "none", "n/a"}

#: Two-letter Latin abbreviations that are still unambiguous in a sentence.
#: "us" and "be" are not here: they are ordinary words.
_SHORT_LATIN = {"uk"}


def _fold(value: Any) -> str:
    """Lowercase, strip accents and collapse spaces (Arabic passes through)."""
    text = unicodedata.normalize("NFKD", str(value or "").strip().lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("’", "'").replace("-", " ")
    return re.sub(r"\s+", " ", text).strip()


def _lookup_aliases() -> Dict[str, str]:
    """Folded alias -> ISO code, for values stored on a profile.

    Includes the bare ISO codes so "DZ" and "dz" in a profile resolve too.
    """
    mapping: Dict[str, str] = {}
    for code, entry in COUNTRIES.items():
        for value in (entry.get("name") or {}).values():
            mapping.setdefault(_fold(value), code)
        mapping.setdefault(_fold(code), code)
    for code, aliases in EXTRA_ALIASES.items():
        for alias in aliases:
            mapping.setdefault(_fold(alias), code)
    return mapping


def _detect_aliases() -> Dict[str, str]:
    """Folded alias -> ISO code, for countries named in a sentence.

    Bare ISO codes are deliberately left out: "be", "ca" and "us" are ordinary
    words in English and French, so matching them would hijack the question.
    Latin aliases must also be at least three characters ("dz" is a profile
    value, not something people type in a question).
    """
    mapping: Dict[str, str] = {}
    for code, entry in COUNTRIES.items():
        for value in (entry.get("name") or {}).values():
            mapping.setdefault(_fold(value), code)
    for code, aliases in EXTRA_ALIASES.items():
        for alias in aliases:
            mapping.setdefault(_fold(alias), code)
    codes = {_fold(code) for code in COUNTRIES}
    return {
        alias: code
        for alias, code in mapping.items()
        if not alias.isascii()
        or (len(alias) >= 3 and alias not in codes)
        or alias in _SHORT_LATIN
    }


def _arabic_stem(value: str) -> str:
    """Reduce an Arabic word to the form used for country matching.

    Strips the definite article and the nisba ending (ي / ية / ين / يون), so
    "المصري", "مصري" and "مصرية" all reduce to "مصر", while an unrelated word
    such as "مصروف" is left untouched and cannot match Egypt by accident.
    """
    text = (value or "").strip()
    if text.startswith("ال") and len(text) > 4:
        text = text[2:]
    for suffix in ("يين", "يون", "ية", "ين", "ي"):
        if text.endswith(suffix) and len(text) > len(suffix) + 1:
            return text[: -len(suffix)]
    return text


_ALIASES = _lookup_aliases()
_DETECT_ALIASES = _detect_aliases()

_LATIN_DETECT = {alias: code for alias, code in _DETECT_ALIASES.items() if alias.isascii()}
_ARABIC_DETECT = {
    alias: code for alias, code in _DETECT_ALIASES.items() if not alias.isascii()
}

# Longest alias first so "united arab emirates" wins over "emirates".
_LATIN_PATTERN = re.compile(
    r"(?<![a-z0-9])("
    + "|".join(re.escape(alias) for alias in sorted(_LATIN_DETECT, key=len, reverse=True))
    + r")(?![a-z0-9])"
) if _LATIN_DETECT else None

# Arabic names that are two words ("المملكة المتحدة") are matched as phrases;
# single words go through the stemmer so adjectives work without false hits.
_ARABIC_PHRASES = {
    alias: code for alias, code in _ARABIC_DETECT.items() if " " in alias
}
_ARABIC_WORDS = {
    _arabic_stem(alias): code
    for alias, code in _ARABIC_DETECT.items()
    if " " not in alias
}
_ARABIC_TOKEN_RE = re.compile(r"[\u0621-\u064a\u0671-\u06d3\u06fa-\u06ff]+")


def code_for(value: Optional[str]) -> Optional[str]:
    """Map a stored label ("Algeria", "Algérie", "DZ", "Other") to an ISO code."""
    folded = _fold(value)
    if folded in _EMPTY_VALUES or not folded:
        return None
    return _ALIASES.get(folded)


def country_name(code: Optional[str], lang: Optional[str] = "en") -> str:
    """Human name of a country in ``en``, ``fr`` or ``ar``."""
    entry = COUNTRIES.get(code or "")
    if not entry:
        return ""
    names = entry.get("name") or {}
    return str(names.get(lang or "en") or names.get("en") or "")


def is_curated(code: Optional[str]) -> bool:
    return bool(COUNTRIES.get(code or "", {}).get("curated"))


def detect_in_question(text: Optional[str]) -> Optional[str]:
    """Return the country named inside a question, or ``None``."""
    folded = _fold(text)
    if not folded:
        return None
    if _LATIN_PATTERN is not None:
        match = _LATIN_PATTERN.search(folded)
        if match:
            return _LATIN_DETECT.get(match.group(1))
    for phrase, code in _ARABIC_PHRASES.items():
        if phrase in folded:
            return code
    for token in _ARABIC_TOKEN_RE.findall(folded):
        code = _ARABIC_WORDS.get(_arabic_stem(token))
        if code:
            return code
    return None


def resolve(
    profile_value: Optional[str] = None,
    question: Optional[str] = None,
    primary: Optional[str] = None,
) -> Dict[str, Any]:
    """Decide the jurisdiction for one turn.

    ``primary`` is the member's current message; ``question`` is that message
    merged with the conversation context. The current message wins, because a
    follow-up may name a new country while the context still mentions the old
    one. ``profile_value`` is the stored jurisdiction/country.
    """
    code = detect_in_question(primary) or detect_in_question(question)
    source = "question"
    if not code:
        code = code_for(profile_value)
        source = "profile"
    if not code:
        code = DEFAULT_CODE
        source = "default"
    return {
        "code": code,
        "name": country_name(code, "en"),
        "curated": is_curated(code),
        "source": source,
    }


def prompt_line(jurisdiction: Dict[str, Any]) -> str:
    """One instruction paragraph for the model prompt."""
    name = jurisdiction.get("name") or "Algeria"
    if jurisdiction.get("curated"):
        return (
            f"The member's jurisdiction is {name}. Answer under {name} law unless the "
            "question names another country, in which case answer for that country and say "
            "so. The curated base is verified Algerian law; prefer it over the web for "
            "Algerian points."
        )
    return (
        f"The member's jurisdiction is {name}. Answer under the law of {name}. Ostade's "
        f"curated legal base covers Algeria only, so for {name} rely on the web sources in "
        f"the retrieved context and state plainly when a point could not be verified for "
        f"{name}. Never cite an Algerian text for a {name} question, and never invent a "
        "law, article, deadline or court name."
    )


def answer_notice(
    jurisdiction: Dict[str, Any], lang: Optional[str] = "en", provided: bool = False
) -> str:
    """Header shown above an answer that has no curated base behind it."""
    if jurisdiction.get("curated"):
        return ""
    name = jurisdiction.get("name") or ""
    code = (lang or "en").lower()
    if provided:
        notices = {
            "ar": (
                f"**الاختصاص: {country_name(jurisdiction.get('code'), 'ar')}** — هذه الإجابة "
                f"مبنية على المصادر التي قدّمتها أنت. تحقّق من النص الرسمي قبل الاعتماد عليها."
            ),
            "fr": (
                f"**Juridiction : {country_name(jurisdiction.get('code'), 'fr')}** — cette "
                f"réponse s'appuie sur les sources que vous avez fournies. Vérifiez le texte "
                f"officiel avant de vous y fier."
            ),
            "en": (
                f"**Jurisdiction: {name}** — this answer is based on the sources you "
                f"provided. Verify it against the official {name} text before relying on it."
            ),
        }
        return notices.get(code, notices["en"])
    notices = {
        "ar": (
            f"**الاختصاص: {country_name(jurisdiction.get('code'), 'ar')}** — لا تتوفر بعد قاعدة "
            f"قانونية مُدقَّقة لهذا البلد، لذا تعتمد هذه الإجابة على مصادر من الويب. تحقّق من "
            f"النص الرسمي قبل الاعتماد عليها."
        ),
        "fr": (
            f"**Juridiction : {country_name(jurisdiction.get('code'), 'fr')}** — Ostade n'a pas "
            f"encore de base juridique vérifiée pour ce pays ; cette réponse s'appuie sur des "
            f"sources web. Vérifiez le texte officiel avant de vous y fier."
        ),
        "en": (
            f"**Jurisdiction: {name}** — Ostade has no curated {name} law base yet, so this "
            f"answer comes from live web sources. Verify it against the official text before "
            f"relying on it."
        ),
    }
    return notices.get(code, notices["en"])
